"""Slots: which hosted readers a deploy's settings build, each with its own key."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
import openai
import pytest
from django.core.exceptions import ImproperlyConfigured
from google.genai import errors as genai_errors

from apps.documents.services.providers.base import (
    EmptyModelReply,
    ModelRefused,
    ModelReplyMissing,
)
from apps.documents.services.providers.gemini import GeminiProvider
from apps.documents.services.providers.openai_provider import OpenAIProvider
from apps.documents.services.readers import (
    AllReadersFailed,
    Deadline,
    SlotMemory,
    build_readers,
    failure_token,
    falls_through,
    is_lasting,
)
from apps.documents.tests.builders import sdk_error

try:  # what google-genai 1.x and later send through
    import httpx2
except ImportError:  # pragma: no cover - an older google-genai
    httpx2 = None


def test_today_settings_build_one_openai_slot(settings):
    settings.OPENAI_API_KEY = "sk-test"

    slots, local = build_readers()

    assert [slot.name for slot in slots] == ["openai"]
    assert local is None


def test_a_second_slot_is_built_from_ocr_provider_2(settings):
    settings.OPENAI_API_KEY = "sk-test"
    settings.OCR_PROVIDER_2 = "openrouter"
    settings.OCR_API_KEY_2 = "sk-test"

    slots, _ = build_readers()

    assert [slot.name for slot in slots] == ["openai", "openrouter"]
    second = slots[1].provider
    assert str(second._client.base_url) == "https://openrouter.ai/api/v1/"
    assert second.model == "openai/gpt-4o"


def test_a_slot_with_no_key_is_skipped_not_a_keyerror(settings):
    slots, local = build_readers()

    assert slots == []
    assert local is None


def test_slot_one_openai_without_base_url_keeps_the_sdk_env(settings, monkeypatch):
    settings.OPENAI_API_KEY = "sk-test"
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:4010/v1")

    slots, _ = build_readers()

    assert str(slots[0].provider._client.base_url).startswith("http://127.0.0.1:4010")


def test_openrouter_ignores_openai_base_url(settings, monkeypatch):
    settings.OPENAI_API_KEY = "sk-test"
    settings.OCR_PROVIDER_2 = "openrouter"
    settings.OCR_API_KEY_2 = "sk-test"
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:4010/v1")

    slots, _ = build_readers()

    assert slots[1].name == "openrouter"
    assert str(slots[1].provider._client.base_url) == "https://openrouter.ai/api/v1/"


def test_hosted_clients_never_retry_on_their_own(settings):
    settings.OPENAI_API_KEY = "sk-test"
    settings.OCR_PROVIDER_2 = "gemini"
    settings.OCR_API_KEY_2 = "g-test"

    with patch("apps.documents.services.providers.gemini.genai") as genai:
        slots, _ = build_readers()

    assert slots[0].provider._client.max_retries == 0
    options = genai.Client.call_args.kwargs["http_options"]
    assert options.retry_options is None
    assert options.timeout == 8000


def _empty_reply():
    reply = MagicMock()
    reply.choices[0].message.content = ""
    reply.choices[0].message.refusal = None
    reply.choices[0].finish_reason = "stop"
    return reply


@pytest.mark.parametrize(
    "seconds_used_by_first_call, calls",
    [(10.0, 2), (16.5, 1)],
    ids=["time_left", "no_time_left"],
)
def test_an_empty_reply_is_retried_only_with_time_left(seconds_used_by_first_call, calls):
    now = SimpleNamespace(t=0.0)
    deadline = Deadline(20, clock=lambda: now.t)

    def slow_empty_reply(**kwargs):
        now.t += seconds_used_by_first_call if now.t == 0.0 else 0.1
        return _empty_reply()

    with patch("apps.documents.services.providers.openai_provider.OpenAI") as client_cls:
        create = client_cls.return_value.chat.completions.create
        create.side_effect = slow_empty_reply
        provider = OpenAIProvider("gpt-4o", "sk-test", None, 8)

        with pytest.raises(EmptyModelReply, match="empty"):
            provider.extract([], "prompt", deadline=deadline)

    assert create.call_count == calls


def _deadline_with(seconds):
    return Deadline(seconds, clock=lambda: 0.0)


def test_a_call_is_capped_by_the_deadline():
    with patch("apps.documents.services.providers.openai_provider.OpenAI") as client_cls:
        create = client_cls.return_value.chat.completions.create
        create.return_value = _empty_reply()
        provider = OpenAIProvider("gpt-4o", "sk-test", None, 8)

        with pytest.raises(EmptyModelReply):
            provider.extract([], "prompt", deadline=_deadline_with(9.0))

    assert create.call_args_list[0].kwargs["timeout"] == 6.0


def test_an_unknown_provider_name_is_improperly_configured(settings):
    settings.OCR_PROVIDER = "tesseract"

    with pytest.raises(ImproperlyConfigured, match="tesseract"):
        build_readers()


def test_deadline_counts_down_from_its_clock():
    now = SimpleNamespace(t=100.0)
    deadline = Deadline(25, clock=lambda: now.t)
    now.t = 110.0

    assert deadline.remaining() == 15.0


def test_all_readers_failed_prints_only_tokens():
    assert str(AllReadersFailed(["openai:429", "openrouter:timeout"])) == (
        "openai:429; openrouter:timeout"
    )


def test_ocr_api_key_overrides_the_provider_key_for_slot_one(settings):
    settings.OPENAI_API_KEY = "sk-provider"
    settings.OCR_API_KEY = "sk-override"

    slots, _ = build_readers()

    assert slots[0].provider._client.api_key == "sk-override"


@pytest.mark.parametrize("value", ["false", "0", "none", "OFF-ish", " "])
def test_an_unknown_ocr_local_value_is_improperly_configured(settings, value):
    settings.OCR_LOCAL = value

    with pytest.raises(ImproperlyConfigured, match="OCR_LOCAL"):
        build_readers()


def test_a_blank_ocr_local_builds_the_no_ai_reader_as_auto_does(settings):
    # DIG-629: `OCR_LOCAL=` in .env, or a Heroku var saved empty, used to raise on every upload
    # and on the readers endpoint, which left the upload page's areas disabled. A blank value
    # means the default, as a blank OCR_PROVIDER or OCR_MODEL does.
    settings.OCR_LOCAL = ""

    _, local = build_readers()

    assert local is not None


@pytest.mark.parametrize("value, built", [("OFF", False), ("Auto", True), ("auto", True)])
def test_ocr_local_is_read_without_regard_to_case(settings, value, built):
    settings.OCR_LOCAL = value

    _, local = build_readers()

    assert (local is not None) is built


def test_clients_after_slot_one_openai_never_take_the_org_or_project_from_the_env(
    settings, monkeypatch
):
    settings.OPENAI_API_KEY = "sk-test"
    settings.OCR_PROVIDER_2 = "openrouter"
    settings.OCR_API_KEY_2 = "sk-test"
    monkeypatch.setenv("OPENAI_ORG_ID", "org-SYNTHETIC")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "proj-SYNTHETIC")

    slots, _ = build_readers()

    assert slots[0].provider._client.organization == "org-SYNTHETIC"
    assert slots[0].provider._client.project == "proj-SYNTHETIC"
    second = slots[1].provider._client
    assert second.organization is None and second.project is None
    headers = second.default_headers
    assert "org-SYNTHETIC" not in str(headers) and "proj-SYNTHETIC" not in str(headers)


def test_an_unknown_second_provider_is_improperly_configured(settings):
    settings.OCR_PROVIDER_2 = "tesseract"

    with pytest.raises(ImproperlyConfigured, match="tesseract"):
        build_readers()


def test_gemini_call_is_capped_by_the_deadline():
    with patch("apps.documents.services.providers.gemini.genai") as genai:
        provider = GeminiProvider("gemini-2.0-flash", "g-test", None, 8)
        generate = genai.Client.return_value.models.generate_content
        generate.return_value = MagicMock(text="{}")

        provider.extract([], "prompt", deadline=_deadline_with(9.0))

    options = generate.call_args.kwargs["config"].http_options
    assert options.timeout == int(min(8, 9.0 - 3) * 1000)


# --- which failures move on to the next reader ---


def _openai_error(cls, status, code=None, message="x", **error):
    """The exception the real SDK raises for ``status`` with this error body. ``cls`` is
    the class it must be, checked so the case names what it tests."""
    exc = sdk_error(status, {"error": {"code": code, "message": message, **error}})
    assert type(exc) is cls
    return exc


def _request():
    return httpx.Request("POST", "https://x")


# OpenRouter's moderation block: a 403 whose error metadata names the reasons and quotes
# the flagged input (a document's words, never read).
MODERATION_403 = {
    "metadata": {"reasons": ["SYNTHETIC"], "flagged_input": "SYNTHETIC TEST DOCUMENT"}
}

OUTAGES = [
    pytest.param(_openai_error(openai.RateLimitError, 429, "billing_not_active"), id="429_billing"),
    pytest.param(_openai_error(openai.RateLimitError, 429, "rate_limit_exceeded"), id="429_rate"),
    pytest.param(_openai_error(openai.AuthenticationError, 401), id="401"),
    pytest.param(_openai_error(openai.APIStatusError, 402), id="402_no_credits"),
    pytest.param(_openai_error(openai.PermissionDeniedError, 403), id="403"),
    pytest.param(_openai_error(openai.NotFoundError, 404), id="404"),
    pytest.param(_openai_error(openai.APIStatusError, 408), id="408_timed_out"),
    pytest.param(_openai_error(openai.InternalServerError, 500), id="500"),
    pytest.param(openai.APITimeoutError(request=_request()), id="timeout"),
    pytest.param(openai.APIConnectionError(request=_request()), id="connection"),
    pytest.param(genai_errors.ServerError(503, {"error": {}}), id="genai_503"),
    pytest.param(genai_errors.ClientError(429, {"error": {}}), id="genai_429"),
    # google-genai's sync path raises the transport's own exceptions, unwrapped.
    pytest.param(httpx.ReadTimeout("x", request=_request()), id="httpx_timeout"),
    pytest.param(httpx.ConnectError("x", request=_request()), id="httpx_connect"),
    *(
        [
            pytest.param(httpx2.ReadTimeout("x"), id="httpx2_timeout"),
            pytest.param(httpx2.ConnectError("x"), id="httpx2_connect"),
        ]
        if httpx2 is not None
        else []
    ),
    pytest.param(
        EmptyModelReply("model reply was empty (finish_reason=stop, refusal=absent)"),
        id="empty_reply",
    ),
]

WOULD_FAIL_ANYWHERE = [
    pytest.param(_openai_error(openai.BadRequestError, 400), id="400"),
    pytest.param(_openai_error(openai.UnprocessableEntityError, 422), id="422"),
    pytest.param(
        _openai_error(openai.PermissionDeniedError, 403, **MODERATION_403), id="403_moderation"
    ),
    pytest.param(
        _openai_error(
            openai.PermissionDeniedError, 403, metadata={"flagged_input": "SYNTHETIC TEST DOCUMENT"}
        ),
        id="403_flagged_input_only",
    ),
    pytest.param(ModelReplyMissing("model reply carried no choices"), id="no_choices_in_a_200"),
    pytest.param(
        ModelRefused("model reply was empty (finish_reason=content_filter, refusal=absent)"),
        id="refused",
    ),
    # Known limit: Gemini reports a bad key as ClientError 400, so it doesn't move on.
    pytest.param(genai_errors.ClientError(400, {"error": {}}), id="genai_400"),
    pytest.param(json.JSONDecodeError("x", "doc", 0), id="not_json"),
]


@pytest.mark.parametrize("exc", OUTAGES)
def test_falls_through_on_outages_and_bad_keys(exc):
    assert falls_through(exc) is True


@pytest.mark.parametrize("exc", WOULD_FAIL_ANYWHERE)
def test_never_falls_through_on_what_would_fail_anywhere(exc):
    assert falls_through(exc) is False


def test_failure_token_carries_no_message_text():
    exc = _openai_error(
        openai.RateLimitError, 429, "billing_not_active", "sk-SECRET quota for org-PRIVATE"
    )

    token = failure_token("openai", exc)

    assert token == "openai:RateLimitError(429,billing_not_active)"
    assert "SECRET" not in token and "PRIVATE" not in token


def test_failure_token_of_a_plain_exception_is_its_class():
    assert failure_token("gemini", EmptyModelReply("words from a filer")) == (
        "gemini:EmptyModelReply"
    )


def test_is_lasting_names_billing_and_bad_key_failures():
    assert is_lasting(_openai_error(openai.RateLimitError, 429, "insufficient_quota"))
    assert is_lasting(_openai_error(openai.AuthenticationError, 401))
    assert not is_lasting(_openai_error(openai.RateLimitError, 429, "rate_limit_exceeded"))
    assert not is_lasting(_openai_error(openai.InternalServerError, 500))


def test_a_real_sdk_429_keeps_its_billing_code():
    # The SDK unwraps {"error": {...}}: the code is on exc.code and in exc.body itself.
    exc = _openai_error(openai.RateLimitError, 429, "billing_not_active")

    assert is_lasting(exc) is True
    assert failure_token("openai", exc) == "openai:RateLimitError(429,billing_not_active)"


def test_openrouter_out_of_credits_is_lasting_and_its_timeout_is_passing():
    assert is_lasting(_openai_error(openai.APIStatusError, 402)) is True
    assert is_lasting(_openai_error(openai.APIStatusError, 408)) is False


def test_a_transport_failure_is_passing_and_named_by_its_class():
    exc = httpx.ConnectError("x", request=_request())

    assert is_lasting(exc) is False
    assert failure_token("gemini", exc) == "gemini:ConnectError"


def test_a_real_gemini_provider_that_cannot_connect_falls_through():
    # A closed local port: the real google-genai client raises its transport's error.
    provider = GeminiProvider("gemini-2.0-flash", "g-test", "http://127.0.0.1:9/", 2)

    with pytest.raises(Exception) as raised:
        provider.extract([], "SYNTHETIC TEST DOCUMENT")

    assert falls_through(raised.value) is True
    assert is_lasting(raised.value) is False


def test_a_moderation_403_is_judged_without_reading_its_values():
    exc = _openai_error(openai.PermissionDeniedError, 403, **MODERATION_403)

    assert falls_through(exc) is False
    token = failure_token("openrouter", exc)
    assert "SYNTHETIC" not in token


def test_a_lasting_failure_keeps_a_slot_open_ten_minutes():
    now = SimpleNamespace(t=0.0)
    memory = SlotMemory(clock=lambda: now.t)
    memory.record("openai", _openai_error(openai.RateLimitError, 429, "billing_not_active"))

    now.t = 599
    assert memory.is_open("openai") is True
    now.t = 601
    assert memory.is_open("openai") is False


def test_a_passing_failure_keeps_a_slot_open_one_minute():
    now = SimpleNamespace(t=0.0)
    memory = SlotMemory(clock=lambda: now.t)
    memory.record("openai", _openai_error(openai.InternalServerError, 500))

    now.t = 59
    assert memory.is_open("openai") is True
    now.t = 61
    assert memory.is_open("openai") is False
