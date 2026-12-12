"""Tesseract and the local reader's wiring. Every document is synthetic."""

import io
import shutil
import subprocess
import time
from unittest.mock import patch

import fitz  # pymupdf
import pytest
from PIL import Image

from apps.documents.models import DocumentType
from apps.documents.services.local_reader import LocalReader, ocr
from apps.documents.services.processor import DocumentProcessor
from apps.documents.services.readers import Deadline, build_readers
from apps.documents.tests.builders import text_pdf

BODY = "SYNTHETIC TEST DOCUMENT\nAccount number: 77120456\nAmount due  $1,034.81"
LETTERHEAD = "Brightwater Regional Hospital"


def _png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (200, 100), "white").save(out, format="PNG")
    return out.getvalue()


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not on PATH")
def test_tesseract_reads_a_rendered_synthetic_bill():
    pdf = fitz.open(stream=text_pdf([BODY], letterhead=LETTERHEAD), filetype="pdf")
    image = pdf[0].get_pixmap(dpi=150).tobytes("png")
    result = LocalReader(handles_images=True).read("", [image], DocumentType.CREDITOR_BILL, 20)
    assert result.fields["creditor_name"] == LETTERHEAD
    assert result.fields["amount_owed"] == "1034.81"
    assert result.reader == "local" and result.read_locally is True


def test_ocr_respects_its_budget():
    def slow(command, **kwargs):
        time.sleep(kwargs["timeout"])
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    with patch.object(ocr.shutil, "which", return_value="/fake/tesseract"):
        with patch.object(ocr.subprocess, "run", side_effect=slow):
            started = time.monotonic()
            assert ocr.ocr_images([_png(), _png()], budget=0.5) == ""
    assert time.monotonic() - started < 1


def test_a_text_only_reader_reads_a_text_layer_bill_and_never_runs_ocr():
    pdf = text_pdf([BODY], letterhead=LETTERHEAD)
    text = f"{LETTERHEAD}\n{BODY}"
    processor = DocumentProcessor([], local=LocalReader(handles_images=False))
    with (
        patch.object(DocumentProcessor, "_text_layer", return_value=text),
        patch("apps.documents.services.local_reader.ocr_images") as ocr_images,
    ):
        result = processor.process(pdf, "application/pdf", DocumentType.CREDITOR_BILL, Deadline(25))
    ocr_images.assert_not_called()
    assert result.fields["creditor_name"] == LETTERHEAD
    assert result.fields["amount_owed"] == "1034.81"
    assert result.reader == "local" and result.read_locally is True


def test_build_readers_gives_the_local_reader_without_tesseract(settings):
    settings.OCR_LOCAL = "auto"
    with patch("apps.documents.services.readers.shutil.which", return_value=None):
        _, local = build_readers()
    assert local.handles_images is False


def test_build_readers_reads_images_when_tesseract_is_found(settings):
    settings.OCR_LOCAL = "auto"
    with patch("apps.documents.services.readers.shutil.which", return_value="/x/tesseract"):
        _, local = build_readers()
    assert local.handles_images is True


def test_build_readers_has_no_local_reader_when_off(settings):
    settings.OCR_LOCAL = "off"
    assert build_readers()[1] is None
