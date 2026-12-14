"""The hosted readers a deploy's settings build, and the clock a request runs on."""

import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx
import openai
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from google.genai import errors as genai_errors

from apps.documents.services.providers.base import (
    BaseOCRProvider,
    EmptyModelReply,
    ModelRefused,
    ModelReplyMissing,
)

try:  # google-genai 1.x and later send through httpx2, and raise its errors unwrapped
    import httpx2
except ImportError:  # pragma: no cover - an older google-genai
    httpx2 = None

# A request that never got an answer: timeouts and connection failures. google-genai's
# sync path raises these as they are, not as one of its own APIError classes.
TRANSPORT_ERRORS: tuple[type[BaseException], ...] = (httpx.TransportError,) + (
    (httpx2.TransportError,) if httpx2 is not None else ()
)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENAI_BASE_URL = "https://api.openai.com/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/"

DEFAULT_MODELS = {
    "openai": "gpt-4o",
    "gemini": "gemini-2.0-flash",
    "openrouter": "openai/gpt-4o",
}
PROVIDER_NAMES = tuple(DEFAULT_MODELS)


class Deadline:
    """Seconds left of one request, counted from when it arrived."""

    def __init__(self, seconds: float, clock=time.monotonic):
        self._clock = clock
        self._end = clock() + seconds

    def remaining(self) -> float:
        return self._end - self._clock()


class AllReadersFailed(RuntimeError):
    """Every reader was tried and none read the document.

    The message is a trail of short tokens (slot and exception class or status code),
    never a provider's error text, a key or the document's words.
    """

    def __init__(self, trail: list[str]):
        super().__init__("; ".join(trail))


@dataclass(frozen=True)
class Slot:
    name: str
    provider: BaseOCRProvider


def _slot(name: str, model: str, api_key: str, base_url: str, *, keep_sdk_env: bool = False):
    """One hosted slot, or None when it has no key (DIG-115).

    Providers are imported here so the documents URLconf doesn't pull an OCR SDK at module
    load. ``keep_sdk_env`` builds an OpenAI client with no base_url, so the SDK still
    reads OPENAI_BASE_URL (the CI fake-OpenAI journey depends on it), and its
    OPENAI_ORG_ID and OPENAI_PROJECT_ID; every other OpenAI client sends neither.
    """
    if not api_key:
        return None
    timeout = settings.OCR_CALL_TIMEOUT_SECONDS
    model = model or DEFAULT_MODELS[name]
    if name == "gemini":
        from apps.documents.services.providers.gemini import GeminiProvider

        provider: BaseOCRProvider = GeminiProvider(
            model, api_key, base_url or GEMINI_BASE_URL, timeout
        )
    else:
        from apps.documents.services.providers.openai_provider import OpenAIProvider

        default_url = OPENROUTER_BASE_URL if name == "openrouter" else OPENAI_BASE_URL
        url = None if keep_sdk_env and not base_url else (base_url or default_url)
        provider = OpenAIProvider(model, api_key, url, timeout, keep_org_env=keep_sdk_env)
    return Slot(name, provider)


def build_readers():
    """The hosted slots from settings, in order, then the no-AI reader.

    Under OCR_LOCAL=auto (or blank) the no-AI reader is always built; it reads images only when
    Tesseract is on PATH, else a text layer only (spec C10). Under "off" there is none.
    """
    name_1 = (settings.OCR_PROVIDER or "openai").lower()
    name_2 = (settings.OCR_PROVIDER_2 or "").lower()
    for name in (name_1, name_2):
        if name and name not in PROVIDER_NAMES:
            raise ImproperlyConfigured(
                f"Unknown OCR provider {name!r}; expected 'openai', 'gemini' or 'openrouter'."
            )

    own_key = {"openai": settings.OPENAI_API_KEY, "gemini": settings.GEMINI_API_KEY}
    slots = [
        _slot(
            name_1,
            settings.OCR_MODEL,
            settings.OCR_API_KEY or own_key.get(name_1, ""),
            settings.OCR_BASE_URL,
            keep_sdk_env=name_1 == "openai",
        )
    ]
    if name_2:
        slots.append(
            _slot(name_2, settings.OCR_MODEL_2, settings.OCR_API_KEY_2, settings.OCR_BASE_URL_2)
        )
    local_mode = (settings.OCR_LOCAL or "auto").lower()  # blank is the default (DIG-629)
    if local_mode not in ("auto", "off"):
        raise ImproperlyConfigured(
            f"Unknown OCR_LOCAL value {settings.OCR_LOCAL!r}; expected 'auto' or 'off'."
        )
    local = None
    if local_mode == "auto":
        from apps.documents.services.local_reader import LocalReader

        local = LocalReader(handles_images=shutil.which("tesseract") is not None)
    return [slot for slot in slots if slot is not None], local


# 402 is OpenRouter's "insufficient credits". 408 (its "request timed out") passes.
LASTING_STATUSES = (401, 402, 403, 404)
FALLING_STATUSES = (*LASTING_STATUSES, 408, 429)
LASTING_429_CODES = ("billing_not_active", "insufficient_quota", "quota_exceeded")
LASTING_SECONDS = 600
PASSING_SECONDS = 60


def _status_and_code(exc: BaseException) -> tuple[int | None, str | None]:
    """The HTTP status and the provider's error code. Never ``str(exc)``: a provider's
    message can quote the key, the org or the document."""
    if isinstance(exc, openai.APIStatusError):
        # The SDK unwraps {"error": {...}}: exc.body is the inner object, and its code is
        # also on exc.code. A code that isn't a string (OpenRouter sends the status) is none.
        code = exc.code
        if code is None and isinstance(exc.body, dict):
            code = exc.body.get("code")
        return exc.status_code, code if isinstance(code, str) else None
    if isinstance(exc, genai_errors.APIError):
        return exc.code, None
    return None, None


def is_moderation_block(exc: BaseException) -> bool:
    """OpenRouter's moderation or guardrail block: an error whose metadata names
    ``reasons`` or ``flagged_input``. Judged by the keys alone: their values are never
    read, logged or stored, because ``flagged_input`` is the document's own words."""
    if not isinstance(exc, openai.APIStatusError) or not isinstance(exc.body, dict):
        return False
    metadata = exc.body.get("metadata")
    return isinstance(metadata, dict) and ("reasons" in metadata or "flagged_input" in metadata)


def falls_through(exc: BaseException) -> bool:
    """Whether the next reader should try, because this one is down, out of quota or
    holds a bad key. What would fail the same way anywhere (a refusal, a 400 or 422, a
    reply that isn't JSON, a moderation block, a reply with no choices) never moves on.

    Known limit: Gemini reports a bad key as ClientError 400, so it doesn't move on.
    """
    if isinstance(exc, ModelRefused | ModelReplyMissing):  # before EmptyModelReply, their parent
        return False
    if isinstance(exc, EmptyModelReply):
        return True
    if isinstance(exc, openai.APIConnectionError):  # timeouts too
        return True
    if isinstance(exc, TRANSPORT_ERRORS):
        return True
    if isinstance(exc, genai_errors.ServerError):
        return True
    if is_moderation_block(exc):
        return False
    status, _ = _status_and_code(exc)
    if status is None:
        return False
    return status in FALLING_STATUSES or status >= 500


def failure_token(slot: str, exc: BaseException) -> str:
    """A short token for logs and the trail: slot, class, status and code, no text."""
    status, code = _status_and_code(exc)
    detail = ",".join(str(part) for part in (status, code) if part is not None)
    return f"{slot}:{type(exc).__name__}" + (f"({detail})" if detail else "")


def is_lasting(exc: BaseException) -> bool:
    """A failure that won't pass in a minute: no billing or quota, or a bad key."""
    status, code = _status_and_code(exc)
    return status in LASTING_STATUSES or (status == 429 and code in LASTING_429_CODES)


class SlotMemory:
    """Which slots failed lately, per process, so a dead slot isn't tried on every upload.

    Keyed by slot position and provider (``"1:openai"``), so two keys of one company are
    remembered apart and the second is still tried when the first fails.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._until: dict[str, float] = {}

    def is_open(self, slot: str) -> bool:
        return self._clock() < self._until.get(slot, 0.0)

    def record(self, slot: str, exc: BaseException) -> None:
        seconds = LASTING_SECONDS if is_lasting(exc) else PASSING_SECONDS
        self._until[slot] = self._clock() + seconds


MEMORY = SlotMemory()
