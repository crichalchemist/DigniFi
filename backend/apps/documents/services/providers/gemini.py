"""Google Gemini provider for document OCR via google-genai SDK."""

from typing import TYPE_CHECKING

from google import genai
from google.genai import types

from .base import BaseOCRProvider, call_timeout

if TYPE_CHECKING:
    from apps.documents.services.readers import Deadline


class GeminiProvider(BaseOCRProvider):
    """
    Gemini vision/text provider.

    Uses text mode (opendataloader-pdf extracted markdown → prompt) when there are no images.
    Uses vision mode (pymupdf JPEG pages or a direct image upload) otherwise, sending one
    inline image part per page, in page order, before the prompt.
    extract() sets response_mime_type="application/json" for reliable structured output.
    """

    def __init__(self, model: str, api_key: str, base_url: str | None, timeout: float):
        self.model = model
        self.timeout = timeout
        # genai counts its timeout in milliseconds and has no retries of its own unless
        # HttpOptions carries retry_options, which it never does here.
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout * 1000), base_url=base_url),
        )

    def classify(self, image_data: bytes, prompt: str) -> str:
        if image_data:
            return self._vision([image_data], prompt)
        return self._text(prompt)

    def extract(
        self, images: list[bytes], prompt: str, *, deadline: "Deadline | None" = None
    ) -> str:
        if images:
            return self._vision(images, prompt, json_mode=True, deadline=deadline)
        return self._text(prompt, json_mode=True, deadline=deadline)

    def _config(self, json_mode: bool, deadline: "Deadline | None"):
        if not json_mode and deadline is None:
            return None
        options = (
            None
            if deadline is None
            else types.HttpOptions(timeout=int(call_timeout(self.timeout, deadline) * 1000))
        )
        return types.GenerateContentConfig(
            response_mime_type="application/json" if json_mode else None,
            http_options=options,
        )

    def _text(
        self, prompt: str, *, json_mode: bool = False, deadline: "Deadline | None" = None
    ) -> str:
        response = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=self._config(json_mode, deadline),
        )
        return response.text or ""

    def _vision(
        self,
        images: list[bytes],
        prompt: str,
        *,
        json_mode: bool = False,
        deadline: "Deadline | None" = None,
    ) -> str:
        image_parts = [
            types.Part.from_bytes(data=image, mime_type="image/jpeg") for image in images
        ]
        response = self._client.models.generate_content(
            model=self.model,
            contents=[*image_parts, prompt],
            config=self._config(json_mode, deadline),
        )
        return response.text or ""
