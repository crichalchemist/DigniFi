"""OpenAI provider for document OCR via the openai SDK."""

import base64
from typing import TYPE_CHECKING, Any

from openai import OpenAI

from .base import BaseOCRProvider, EmptyModelReply, ModelRefused, call_timeout

if TYPE_CHECKING:
    from apps.documents.services.readers import Deadline

# One empty-reply retry needs room for a second call and the 3 s the deadline keeps free.
_RETRY_NEEDS_SECONDS = 4


class OpenAIProvider(BaseOCRProvider):
    """
    OpenAI vision/text provider.

    Uses text mode (opendataloader-pdf extracted markdown → prompt) when there are no images.
    Uses vision mode (pymupdf JPEG pages or a direct image upload) otherwise, sending one
    image_url part per page, in page order, before the prompt.
    extract() sets response_format={"type": "json_object"} for reliable structured output;
    that mode requires the word "json" in the prompt, which the extraction prompts satisfy
    ("Return ONLY a valid JSON object").

    Module is named openai_provider.py rather than openai.py so it cannot shadow the
    installed ``openai`` package for anything importing it by name.
    """

    def __init__(self, model: str, api_key: str, base_url: str | None, timeout: float):
        self.model = model
        self.timeout = timeout
        # No base_url means the SDK reads OPENAI_BASE_URL itself. The SDK never retries
        # on its own: the reader chain decides what a failure means.
        extra = {"base_url": base_url} if base_url else {}
        self._client = OpenAI(api_key=api_key, max_retries=0, timeout=timeout, **extra)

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

    def _text(
        self, prompt: str, *, json_mode: bool = False, deadline: "Deadline | None" = None
    ) -> str:
        return self._complete(
            [{"type": "text", "text": prompt}], json_mode=json_mode, deadline=deadline
        )

    def _vision(
        self,
        images: list[bytes],
        prompt: str,
        *,
        json_mode: bool = False,
        deadline: "Deadline | None" = None,
    ) -> str:
        # image/jpeg is hardcoded to match GeminiProvider: DocumentProcessor renders
        # PDF pages to JPEG and does not thread the original MIME type through.
        content: list[dict[str, Any]] = []
        for image in images:
            encoded = base64.b64encode(image).decode()
            content.append(
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}}
            )
        content.append({"type": "text", "text": prompt})
        return self._complete(content, json_mode=json_mode, deadline=deadline)

    def _complete(
        self,
        content: list[dict[str, Any]],
        *,
        json_mode: bool,
        deadline: "Deadline | None" = None,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": content}],
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        kwargs["timeout"] = call_timeout(self.timeout, deadline)
        choice = self._client.chat.completions.create(**kwargs).choices[0]
        # An empty reply is often a one-off, so it gets one retry. A refusal or a
        # content filter would only repeat, so neither is retried.
        refused = bool(choice.message.refusal) or choice.finish_reason == "content_filter"
        has_time = deadline is None or deadline.remaining() >= _RETRY_NEEDS_SECONDS
        if not (choice.message.content or "").strip() and not refused and has_time:
            kwargs["timeout"] = call_timeout(self.timeout, deadline)
            choice = self._client.chat.completions.create(**kwargs).choices[0]
        reply = choice.message.content or ""
        if not reply.strip():
            message = (
                f"model reply was empty (finish_reason={choice.finish_reason}, "
                f"refusal={'present' if choice.message.refusal else 'absent'})"
            )
            refused = bool(choice.message.refusal) or choice.finish_reason == "content_filter"
            raise (ModelRefused if refused else EmptyModelReply)(message)
        return reply
