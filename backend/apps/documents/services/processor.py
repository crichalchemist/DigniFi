import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from typing import Any, Protocol

try:
    import opendataloader_pdf
except ImportError:
    opendataloader_pdf = None

from apps.documents.models import DocumentType, OCRFailureReason
from apps.documents.services import readers
from apps.documents.services.providers.base import EmptyModelReply
from apps.documents.services.providers.prompts.image_extraction import build_image_extraction_prompt
from apps.documents.services.providers.prompts.text_extraction import build_text_extraction_prompt
from apps.documents.services.readers import (
    AllReadersFailed,
    Deadline,
    Slot,
    SlotMemory,
    failure_token,
    falls_through,
)

logger = logging.getLogger(__name__)

_MIN_TEXT_LENGTH = 30
_MAX_SCANNED_PAGES = 3
_MIN_HOSTED_SECONDS = 4


@dataclass
class ExtractionResult:
    fields: dict[str, Any] = field(default_factory=dict)
    confidence: dict[str, Any] = field(default_factory=dict)
    detected_type: str = ""
    error: str = ""
    # openai | gemini | openrouter | local | none
    reader: str = ""
    # "" | service_unavailable | no_reader | processing_error | nothing_found; an error with
    # no failure is a processing_error.
    failure: str = ""
    incomplete: bool = False
    read_locally: bool = False


class LocalReader(Protocol):
    """The no-AI reader. ``handles_images`` is False when it can read a text layer only."""

    handles_images: bool

    def read(
        self, text: str, images: list[bytes], doc_type: str, budget: float
    ) -> ExtractionResult: ...


def _found_nothing(fields: dict[str, Any]) -> bool:
    return not any(value not in (None, "", [], {}) for value in fields.values())


def _outage(trail: list[str]) -> ExtractionResult:
    return ExtractionResult(
        error=str(AllReadersFailed(trail)),
        failure=OCRFailureReason.SERVICE_UNAVAILABLE,
        reader="none",
    )


def _read_odl_output(output_dir: str) -> str:
    for fname in os.listdir(output_dir):
        if fname.endswith(".md") or fname.endswith(".txt"):
            with open(os.path.join(output_dir, fname)) as f:
                return f.read()
    return ""


def _pdf_to_page_images(pdf_bytes: bytes, max_pages: int = _MAX_SCANNED_PAGES) -> list[bytes]:
    """Render the first ``max_pages`` pages as JPEG bytes, in page order. A PDF with
    no pages gives an empty list."""
    import fitz  # pymupdf

    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        return [doc[i].get_pixmap(dpi=150).tobytes("jpeg") for i in range(min(len(doc), max_pages))]


def _page_count(pdf_bytes: bytes) -> int:
    import fitz  # pymupdf

    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        return len(doc)


class DocumentProcessor:
    """Reads a document through the hosted slots in order, then the no-AI reader.

    A hosted reader that answers, even with nothing found, ends the list (C2). One that is
    down, out of quota or holds a bad key falls through to the next (``falls_through``);
    anything else stops the chain. No hosted call starts with under 4 s left.
    """

    def __init__(
        self,
        slots: list[Slot],
        local: LocalReader | None = None,
        memory: SlotMemory | None = None,
    ):
        self._slots = slots
        self._local = local
        # Looked up on the module at construction, so a test that swaps readers.MEMORY
        # gets a fresh one.
        self._memory = memory if memory is not None else readers.MEMORY

    def process(
        self, file_bytes: bytes, mime_type: str, doc_type: str, deadline: Deadline
    ) -> ExtractionResult:
        capped = False  # pages past _MAX_SCANNED_PAGES were never read
        try:
            if mime_type in ("image/jpeg", "image/png", "image/webp"):
                text, images = "", [file_bytes]
            elif mime_type == "application/pdf":
                text = self._text_layer(file_bytes)
                images = []
                if len(text.strip()) < _MIN_TEXT_LENGTH:
                    text = ""
                    images = _pdf_to_page_images(file_bytes)
                    if not images:
                        # An empty list means text mode to a provider, so it must not reach one.
                        return ExtractionResult(error="PDF has no pages", reader="none")
                    if len(images) >= _MAX_SCANNED_PAGES:
                        capped = _page_count(file_bytes) > _MAX_SCANNED_PAGES
            else:
                return ExtractionResult(error=f"Unsupported MIME type: {mime_type}", reader="none")
            return self._read(text, images, doc_type, deadline, capped)
        except Exception as exc:
            # error_message is operations-only (spec §4.7). EmptyModelReply's own text names
            # finish_reason and never quotes the model; any other exception keeps only its
            # class name, because a provider's error text can carry account or project details.
            return ExtractionResult(
                error=str(exc) if isinstance(exc, EmptyModelReply) else type(exc).__name__,
                reader="none",
            )

    def _read(
        self,
        text: str,
        images: list[bytes],
        doc_type: str,
        deadline: Deadline,
        capped: bool = False,
    ) -> ExtractionResult:
        if images:
            prompt = build_image_extraction_prompt(doc_type)
        else:
            prompt = build_text_extraction_prompt(doc_type, text)

        trail: list[str] = []
        for position, slot in enumerate(self._slots, start=1):
            # Remembered by position too, so a second key of the same company is still tried.
            key = f"{position}:{slot.name}"
            if self._memory.is_open(key):
                trail.append(f"{slot.name}:skipped(open)")
                continue
            if deadline.remaining() < _MIN_HOSTED_SECONDS:
                trail.append(f"{slot.name}:skipped(time)")
                continue
            try:
                raw = slot.provider.extract(images, prompt, deadline=deadline)
            except Exception as exc:
                if not falls_through(exc):
                    return ExtractionResult(
                        error=str(exc) if isinstance(exc, EmptyModelReply) else type(exc).__name__,
                        failure=OCRFailureReason.PROCESSING_ERROR,
                        reader=slot.name,
                    )
                self._memory.record(key, exc)
                token = failure_token(slot.name, exc)
                trail.append(token)
                # The token only: no message text, no traceback (DIG-105).
                logger.warning("OCR reader fell through: %s", token)
                continue
            result = self._parse_result(raw, doc_type)
            result.reader = slot.name
            return result

        return self._read_locally(text, images, doc_type, deadline, trail, capped)

    def _read_locally(
        self,
        text: str,
        images: list[bytes],
        doc_type: str,
        deadline: Deadline,
        trail: list[str],
        capped: bool = False,
    ) -> ExtractionResult:
        local = self._local
        if local is None or (images and not local.handles_images):
            if trail:
                return _outage(trail)
            return ExtractionResult(
                error="No reader accepts this file.",
                failure=OCRFailureReason.NO_READER,
                reader="none",
            )
        try:
            result = local.read(text, images, doc_type, max(deadline.remaining() - 3, 0))
        except Exception as exc:
            logger.warning("OCR local reader failed: %s", type(exc).__name__)
            if trail:
                return _outage([*trail, f"local:{type(exc).__name__}"])
            return ExtractionResult(error=type(exc).__name__, reader="local")
        if trail and not result.error and _found_nothing(result.fields):
            # The AI readers never got to try (C3).
            return _outage([*trail, "local:empty"])
        result.reader = "local"
        result.read_locally = True
        if capped and doc_type == DocumentType.CREDIT_REPORT:
            result.incomplete = True  # its later pages may hold accounts
        return result

    @staticmethod
    def _text_layer(pdf_bytes: bytes) -> str:
        text = ""
        with tempfile.TemporaryDirectory() as tmp_in, tempfile.TemporaryDirectory() as tmp_out:
            pdf_path = os.path.join(tmp_in, "document.pdf")
            with open(pdf_path, "wb") as f:
                f.write(pdf_bytes)

            # opendataloader-pdf shells out to `java`; if the JRE (or the
            # package itself) is missing, degrade to the vision path rather
            # than failing the whole upload.
            if opendataloader_pdf is not None:
                try:
                    # image_output="off": a scanned page yields no text, so it routes
                    # to vision instead of sending image placeholders to the text
                    # prompt. include_header_footer=True keeps the letterhead, where
                    # creditor names and account numbers usually sit.
                    opendataloader_pdf.convert(
                        input_path=[pdf_path],
                        output_dir=tmp_out,
                        format="markdown",
                        image_output="off",
                        include_header_footer=True,
                    )
                    text = _read_odl_output(tmp_out)
                except Exception as exc:
                    logger.warning(
                        "opendataloader-pdf text extraction failed (%s); "
                        "falling back to vision OCR",
                        type(exc).__name__,
                    )
            else:
                logger.warning("opendataloader-pdf not installed; using vision OCR for PDF")
        return text

    def _parse_result(self, raw: str, doc_type: str) -> ExtractionResult:
        try:
            clean = raw.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
            data = json.loads(clean)
            # An all-null reply (a cover page) carries "confidence_score": null.
            confidence_score = int(data.pop("confidence_score", None) or 0)
            return ExtractionResult(
                fields=data,
                confidence={"overall": confidence_score},
                detected_type=doc_type,
            )
        except (json.JSONDecodeError, ValueError):
            return ExtractionResult(
                fields={},
                confidence={"overall": 0},
                detected_type=doc_type,
                error=f"model reply was not valid JSON ({len(raw)} characters)",
            )
