"""OpenAI provider for document OCR via the openai SDK."""

import base64
from typing import TYPE_CHECKING, Any

from openai import OpenAI

from .base import BaseOCRProvider, EmptyModelReply, ModelRefused, ModelReplyMissing, call_timeout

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

    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str | None,
        timeout: float,
        *,
        keep_org_env: bool = True,
    ):
        self.model = model
        self.timeout = timeout
        # No base_url means the SDK reads OPENAI_BASE_URL itself. The SDK never retries
        # on its own: the reader chain decides what a failure means.
        extra = {"base_url": base_url} if base_url else {}
        self._client = OpenAI(api_key=api_key, max_retries=0, timeout=timeout, **extra)
        if not keep_org_env:
            # The SDK fills these from OPENAI_ORG_ID and OPENAI_PROJECT_ID and sends them
            # as headers. They belong to slot 1's OpenAI account, never to another slot's.
            self._client.organization = None
            self._client.project = None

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
        choice = self._first_choice(kwargs)
        # An empty reply is often a one-off, so it gets one retry. A refusal or a
        # content filter would only repeat, so neither is retried.
        has_time = deadline is None or deadline.remaining() >= _RETRY_NEEDS_SECONDS
        if not (choice.message.content or "").strip() and not _refused(choice) and has_time:
            kwargs["timeout"] = call_timeout(self.timeout, deadline)
            choice = self._first_choice(kwargs)
        # Judged on the reply kept: a retry that is refused is still a refusal.
        refused = _refused(choice)
        reply = choice.message.content or ""
        if not reply.strip():
            message = (
                f"model reply was empty (finish_reason={choice.finish_reason}, "
                f"refusal={'present' if choice.message.refusal else 'absent'})"
            )
            raise (ModelRefused if refused else EmptyModelReply)(message)
        return reply

    def _first_choice(self, kwargs: dict[str, Any]):
        choices = getattr(self._client.chat.completions.create(**kwargs), "choices", None)
        if not choices:
            # OpenRouter's HTTP 200 with an error in its body. The body is never quoted.
            raise ModelReplyMissing("model reply carried no choices")
        return choices[0]


def _refused(choice) -> bool:
    return bool(choice.message.refusal) or choice.finish_reason == "content_filter"
