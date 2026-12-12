"""The hosted readers a deploy's settings build, and the clock a request runs on."""

import time
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.documents.services.providers.base import BaseOCRProvider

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
    reads OPENAI_BASE_URL (the CI fake-OpenAI journey depends on it).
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
        provider = OpenAIProvider(model, api_key, url, timeout)
    return Slot(name, provider)


def build_readers() -> tuple[list[Slot], None]:
    """The hosted slots from settings, in order, then the local reader (Task 4: None)."""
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
    return [slot for slot in slots if slot is not None], None
