"""Slots: which hosted readers a deploy's settings build, each with its own key."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.documents.services.providers.base import EmptyModelReply
from apps.documents.services.providers.openai_provider import OpenAIProvider
from apps.documents.services.readers import AllReadersFailed, Deadline, build_readers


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
    settings.OCR_PROVIDER_2 = "openrouter"
    settings.OCR_API_KEY_2 = "sk-test"
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:4010/v1")

    slots, _ = build_readers()

    assert str(slots[0].provider._client.base_url) == "https://openrouter.ai/api/v1/"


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


class _Deadline:
    def __init__(self, *remaining):
        self._remaining = list(remaining)

    def remaining(self):
        return self._remaining.pop(0) if len(self._remaining) > 1 else self._remaining[0]


def _empty_reply():
    reply = MagicMock()
    reply.choices[0].message.content = ""
    reply.choices[0].message.refusal = None
    reply.choices[0].finish_reason = "stop"
    return reply


@pytest.mark.parametrize(
    "remaining, calls",
    [((20.0, 10.0), 2), ((20.0, 3.5), 1)],
    ids=["time_left", "no_time_left"],
)
def test_an_empty_reply_is_retried_only_with_time_left(remaining, calls):
    with patch("apps.documents.services.providers.openai_provider.OpenAI") as client_cls:
        create = client_cls.return_value.chat.completions.create
        create.return_value = _empty_reply()
        provider = OpenAIProvider("gpt-4o", "sk-test", None, 8)

        with pytest.raises(EmptyModelReply, match="empty"):
            provider.extract([], "prompt", deadline=_Deadline(*remaining))

    assert create.call_count == calls


def test_a_call_is_capped_by_the_deadline():
    with patch("apps.documents.services.providers.openai_provider.OpenAI") as client_cls:
        create = client_cls.return_value.chat.completions.create
        create.return_value = _empty_reply()
        provider = OpenAIProvider("gpt-4o", "sk-test", None, 8)

        with pytest.raises(EmptyModelReply):
            provider.extract([], "prompt", deadline=_Deadline(9.0, 3.0))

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
