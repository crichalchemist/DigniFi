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
from apps.documents.services.processor import (
    DocumentProcessor,
    ExtractionResult,
    opendataloader_pdf,
)
from apps.documents.services.readers import Deadline, build_readers
from apps.documents.tests.builders import scanned_pdf, text_pdf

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
            assert ocr.ocr_images([_png(), _png()], budget=0.5) == ("", False)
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


def test_a_phone_photo_is_turned_upright_by_its_exif_before_ocr():
    # Stored landscape (300 x 100) with orientation 6: the photo is portrait.
    exif = Image.Exif()
    exif[0x0112] = 6
    out = io.BytesIO()
    Image.new("RGB", (300, 100), "white").save(out, format="JPEG", exif=exif.tobytes())

    prepared = Image.open(io.BytesIO(ocr._prepared(out.getvalue())))

    assert prepared.height > prepared.width


def test_ocr_says_when_a_page_went_unread():
    def fails_on_page_two(command, **kwargs):
        code = 0 if not fails_on_page_two.calls else 1
        fails_on_page_two.calls += 1
        return subprocess.CompletedProcess(command, code, stdout=b"SYNTHETIC TEST DOCUMENT")

    fails_on_page_two.calls = 0
    with patch.object(ocr.shutil, "which", return_value="/fake/tesseract"):
        with patch.object(ocr.subprocess, "run", side_effect=fails_on_page_two):
            text, all_read = ocr.ocr_images([_png(), _png()], budget=5)

    assert text == "SYNTHETIC TEST DOCUMENT"
    assert all_read is False


REPORT = (
    "SYNTHETIC TEST DOCUMENT\nCredit report\n\nCreditor: Maple Ridge Bank\n"
    "Account number: 4111-0000-5555\nBalance: $955.12"
)


@pytest.mark.parametrize("all_read, incomplete", [(True, False), (False, True)])
def test_a_credit_report_with_unread_pages_is_incomplete(all_read, incomplete):
    with patch("apps.documents.services.local_reader.ocr_images", return_value=(REPORT, all_read)):
        result = LocalReader(handles_images=True).read("", [_png()], DocumentType.CREDIT_REPORT, 20)

    assert [t["creditor_name"] for t in result.fields["tradelines"]] == ["Maple Ridge Bank"]
    assert result.incomplete is incomplete


class _ReadsEveryAccount:
    handles_images = True

    def read(self, text, images, doc_type, budget):
        return ExtractionResult(
            fields={"tradelines": [{"creditor_name": "SYNTHETIC Bank", "amount_owed": "1.00"}]},
            detected_type=doc_type,
        )


@pytest.mark.parametrize("pages, incomplete", [(3, False), (4, True)])
def test_a_scanned_credit_report_past_the_page_cap_is_incomplete(pages, incomplete):
    pdf = scanned_pdf([(300, 400)] * pages)
    processor = DocumentProcessor([], local=_ReadsEveryAccount())

    with patch.object(DocumentProcessor, "_text_layer", return_value=""):
        result = processor.process(pdf, "application/pdf", DocumentType.CREDIT_REPORT, Deadline(25))

    assert result.read_locally is True
    assert result.incomplete is incomplete


@pytest.mark.skipif(
    shutil.which("java") is None or opendataloader_pdf is None,
    reason="the real-JVM local read needs `java` on PATH and opendataloader-pdf installed",
)
def test_the_real_text_layer_of_a_bill_reads_without_a_hash_or_a_wrong_account():
    # What production's local reader sees on Heroku: opendataloader's markdown, with a
    # large letterhead as a heading and the labels folded into one paragraph.
    pdf = text_pdf(
        [
            "SYNTHETIC TEST DOCUMENT\nAccount Number: 4417-2290-15\nStatement Date: 11/20/2025\n"
            "Amount Due: $84.12\nDue Date: 12/15/2025"
        ],
        letterhead="Lakeshore Electric Cooperative",
        letterhead_size=22,
    )
    processor = DocumentProcessor([], local=LocalReader(handles_images=False))

    result = processor.process(pdf, "application/pdf", DocumentType.CREDITOR_BILL, Deadline(60))

    assert result.read_locally is True
    assert result.fields["creditor_name"] == "Lakeshore Electric Cooperative"
    assert result.fields["account_number"] in ("4417-2290-15", "")
    assert result.fields.get("amount_owed") in ("84.12", None)
