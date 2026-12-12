"""Synthetic uploads and model replies for document tests.

Every value here is invented. Nothing is a real person, account or creditor.
"""

import fitz  # pymupdf
import httpx
import openai
from openai import OpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessage
from openai.types.chat.chat_completion import Choice


def text_pdf(pages: list[str], letterhead: str = "", letterhead_size: float = 9) -> bytes:
    """A PDF with a real text layer, one page per string. A letterhead, when given, is
    printed at the top of every page (small by default), where a bill puts the creditor's
    name. A large one comes out of opendataloader as a markdown heading."""
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        if letterhead:
            page.insert_text(
                (72, max(30, letterhead_size + 12)), letterhead, fontsize=letterhead_size
            )
        page.insert_text((72, 200), text, fontsize=11)
    return doc.tobytes()


def scanned_pdf(page_sizes: list[tuple[int, int]]) -> bytes:
    """An image-only PDF, like a phone scan: one page per (width, height) in points,
    each covered by a picture and carrying no text layer."""
    doc = fitz.open()
    for shade, (width, height) in enumerate(page_sizes):
        picture = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
        picture.clear_with(40 + 50 * shade)
        page = doc.new_page(width=width, height=height)
        page.insert_image(page.rect, pixmap=picture)
    return doc.tobytes()


def pdf_with_no_pages() -> bytes:
    """A well-formed PDF whose page tree is empty. Written by hand, because pymupdf
    refuses to save a document with no pages."""
    return (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\n"
        b"trailer<</Root 1 0 R>>\n"
        b"%%EOF\n"
    )


def openai_answering(status: int, body: dict) -> OpenAI:
    """A real OpenAI client whose every call gets ``status`` and ``body`` back, through
    httpx's MockTransport: nothing leaves the machine."""

    def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=body)

    return OpenAI(
        api_key="sk-test",
        base_url="https://example.invalid/v1",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(answer)),
    )


def sdk_error(status: int, body: dict) -> Exception:
    """The exception the openai SDK itself raises for an HTTP error, so a test sees the
    shape production sees (the SDK unwraps ``{"error": {...}}`` into ``exc.body``)."""
    try:
        openai_answering(status, body).chat.completions.create(model="gpt-4o", messages=[])
    except openai.APIStatusError as exc:
        return exc
    raise AssertionError(f"the SDK raised nothing for HTTP {status}")


def chat_completion(
    content: str | None, *, finish_reason: str = "stop", refusal: str | None = None
) -> ChatCompletion:
    """What openai's chat.completions.create returns, built from the SDK's own types so
    a test cannot read an attribute the real reply lacks."""
    return ChatCompletion(
        id="chatcmpl-test",
        object="chat.completion",
        created=0,
        model="gpt-4o",
        choices=[
            Choice(
                index=0,
                finish_reason=finish_reason,
                message=ChatCompletionMessage(role="assistant", content=content, refusal=refusal),
            )
        ],
    )
