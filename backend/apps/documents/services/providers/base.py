"""Abstract base class for OCR providers."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.documents.services.readers import Deadline


class EmptyModelReply(RuntimeError):
    """The model sent back no text, after a retry where one could help.

    The message names ``finish_reason`` and whether a refusal was present. It never
    includes the refusal's wording, because it is stored in ``OCRResult.error_message``
    and a refusal can quote the filer's document.
    """


class ModelRefused(EmptyModelReply):
    """The model refused, or its content filter fired. Repeating the call would only
    repeat the refusal, so no later reader is tried either."""


class ModelReplyMissing(EmptyModelReply):
    """The reply carried no choices at all, as OpenRouter's HTTP 200 with an error in
    its body does. Its body may be a block DigniFi can't read, so no later reader is
    tried. The message never quotes the body."""


def call_timeout(configured: float, deadline: "Deadline | None") -> float:
    """One SDK call's cap: the configured timeout, or less when the deadline is near
    (the last 3 s stay free for the rest of the request)."""
    if deadline is None:
        return configured
    return min(configured, deadline.remaining() - 3)


class BaseOCRProvider(ABC):
    """
    Abstract base class for OCR providers.

    Implementations: GeminiProvider, OpenAIProvider
    """

    @abstractmethod
    def classify(self, image_data: bytes, prompt: str) -> str:
        """
        Classify document type.

        Args:
            image_data: Raw image bytes (PDF/JPG/PNG)
            prompt: Classification prompt

        Returns:
            Document type code (e.g., "pay_stub")
        """
        pass

    @abstractmethod
    def extract(
        self, images: list[bytes], prompt: str, *, deadline: "Deadline | None" = None
    ) -> str:
        """
        Extract structured data from document.

        Args:
            images: JPEG bytes, one per page, in page order (a direct photo upload is a
                one-item list). An empty list means text mode: the document's text is
                already inside the prompt.
            prompt: Extraction prompt with JSON schema
            deadline: the request's clock; each SDK call is capped by it (``call_timeout``)

        Returns:
            JSON string with extracted data
        """
        pass
