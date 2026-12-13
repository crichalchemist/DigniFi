"""The readers endpoint, "Try again" on kept files, stuck rows and the serializer's new fields.

Every document here is invented: SYNTHETIC TEST DOCUMENT.
"""

import json
import threading
from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.utils import timezone
from rest_framework.test import APIClient

from apps.districts.models import District
from apps.documents import views
from apps.documents.models import DocumentType, OCRResult, OCRStatus, UploadedDocument
from apps.documents.services.processor import ExtractionResult
from apps.intake.models import DebtInfo, IntakeSession
from apps.users.models import User


@pytest.fixture(autouse=True)
def _clean_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def filer(transactional_db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    district = District.objects.create(
        code="ILND", name="Illinois Northern", state="IL", court_name="U.S. Bankruptcy Court ILND"
    )
    user = User.objects.create_user(username="rereader", password="pass")
    session = IntakeSession.objects.create(user=user, district=district)
    client = APIClient()
    client.force_authenticate(user=user)
    return client, session


def make_doc(session, *, status=OCRStatus.FAILED, reason="service_unavailable", age=0, file=True):
    doc = UploadedDocument.objects.create(
        session=session,
        uploaded_by=session.user,
        document_type=DocumentType.CREDITOR_BILL,
        user_declared_type=DocumentType.CREDITOR_BILL,
        original_filename="bill.jpg",
        file_size=10,
        mime_type="image/jpeg",
        file="documents/never-saved.jpg",
    )
    if file:
        doc.file.save("bill.jpg", ContentFile(b"SYNTHETIC TEST DOCUMENT"), save=True)
    OCRResult.objects.create(
        document=doc,
        status=status,
        failure_reason=reason if status == OCRStatus.FAILED else "",
        ocr_provider="pending",
        processing_started_at=timezone.now() - timedelta(seconds=age),
        extracted_data="{}",
        confidence_scores={},
        overall_confidence=0,
    )
    return doc


BILL = ExtractionResult(
    fields={"creditor_name": "SYNTHETIC TEST DOCUMENT Clinic", "amount_owed": "10.00"},
    confidence={"overall": 90},
    detected_type=DocumentType.CREDITOR_BILL,
    reader="openai",
)


def reads(result=BILL, gate=None, entered=None):
    """Stand in for the processor; ``gate`` holds the read until it is set."""
    processor = MagicMock()

    def process(*args, **kwargs):
        if entered is not None:
            entered.set()
        if gate is not None:
            assert gate.wait(10)
        return result

    processor.process.side_effect = process
    return patch("apps.documents.views._get_processor", return_value=processor)


# --- readers ---


def test_readers_names_every_company_and_no_key(filer, settings):
    client, _ = filer
    settings.OCR_PROVIDER, settings.OPENAI_API_KEY = "openai", "sk-secret-one"
    settings.OCR_PROVIDER_2, settings.OCR_API_KEY_2 = "gemini", "sk-secret-two"
    settings.OCR_LOCAL = "off"

    response = client.get("/api/documents/readers/")

    assert response.status_code == 200
    assert response.json() == {
        "hosted": [{"company": "OpenAI"}, {"company": "Google"}],
        "local": False,
        "persist": settings.UPLOADS_PERSIST,
    }
    assert "sk-" not in response.content.decode()


@pytest.mark.parametrize(
    "model, who",
    [
        ("openai/gpt-4o", "OpenAI"),
        ("google/gemini-2.0-flash", "Google"),
        ("anthropic/claude-x", "Anthropic"),
        ("meta/llama", "another AI company"),
    ],
)
def test_openrouter_names_who_it_passes_to(filer, settings, model, who):
    client, _ = filer
    settings.OCR_PROVIDER, settings.OCR_API_KEY, settings.OCR_MODEL = "openrouter", "k", model
    settings.OCR_LOCAL = "off"

    assert client.get("/api/documents/readers/").json()["hosted"] == [
        {"company": "OpenRouter", "passes_to": who}
    ]


def test_readers_reports_text_pdf_only_when_tesseract_is_missing(filer, settings):
    client, _ = filer
    settings.OCR_LOCAL = "auto"
    with patch("apps.documents.services.readers.shutil.which", return_value=None):
        assert client.get("/api/documents/readers/").json()["local"] == "text_pdf"
    with patch("apps.documents.services.readers.shutil.which", return_value="/bin/tesseract"):
        assert client.get("/api/documents/readers/").json()["local"] == "full"


# --- reread ---


def test_reread_reads_a_saved_file_again(filer):
    client, session = filer
    doc = make_doc(session)

    with reads():
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 200
    ocr = OCRResult.objects.get(document=doc)
    assert ocr.status == OCRStatus.COMPLETED
    assert ocr.drafts_added == 1
    assert DebtInfo.objects.filter(session=session).count() == 1
    assert response.json()["ocr_result"]["read_by"] == "ai"


def test_reread_refuses_a_row_that_was_read(filer):
    client, session = filer
    doc = make_doc(session, status=OCRStatus.COMPLETED)

    with reads():
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 400
    assert not DebtInfo.objects.filter(session=session).exists()


def test_a_second_reread_while_one_runs_is_refused(filer):
    # Real threads on one database: Django's sqlite test DB is a shared in-memory
    # database, so the worker thread and this one see the same rows.
    client, session = filer
    doc = make_doc(session)
    gate, entered = threading.Event(), threading.Event()
    first = {}

    def first_press():
        c = APIClient()
        c.force_authenticate(user=session.user)
        first["response"] = c.post(f"/api/documents/{doc.id}/reread/")

    with reads(gate=gate, entered=entered):
        thread = threading.Thread(target=first_press)
        thread.start()
        assert entered.wait(10)
        try:
            second = client.post(f"/api/documents/{doc.id}/reread/")
        finally:
            gate.set()
            thread.join(15)

    assert second.status_code == 409
    assert first["response"].status_code == 200
    assert DebtInfo.objects.filter(session=session).count() == 1


def test_a_list_during_a_reread_of_an_old_upload_leaves_it_reading(filer):
    client, session = filer
    doc = make_doc(session, age=600)
    gate, entered = threading.Event(), threading.Event()

    def press():
        c = APIClient()
        c.force_authenticate(user=session.user)
        c.post(f"/api/documents/{doc.id}/reread/")

    with reads(gate=gate, entered=entered):
        thread = threading.Thread(target=press)
        thread.start()
        assert entered.wait(10)
        try:
            listed = client.get(f"/api/documents/?session_id={session.id}").json()
            status_mid = listed[0]["ocr_result"]["status"]
        finally:
            gate.set()
            thread.join(15)

    assert status_mid == "processing"
    assert OCRResult.objects.get(document=doc).status == OCRStatus.COMPLETED


def test_a_stale_processing_row_can_be_reread(filer):
    client, session = filer
    doc = make_doc(session, status=OCRStatus.PROCESSING, age=600)

    with reads():
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 200
    assert OCRResult.objects.get(document=doc).status == OCRStatus.COMPLETED


def test_a_successful_reread_clears_the_old_failure(filer):
    client, session = filer
    doc = make_doc(session)
    OCRResult.objects.filter(document=doc).update(error_message="old", unfinished=True)

    with reads():
        client.post(f"/api/documents/{doc.id}/reread/")

    ocr = OCRResult.objects.get(document=doc)
    assert (ocr.failure_reason, ocr.error_message, ocr.unfinished) == ("", "", False)


def test_a_press_that_loses_the_race_after_the_status_check_is_refused(filer):
    # The real race: two presses both pass the read-check before either writes. Here the
    # other press lands between the check and the transition (the storage call runs there).
    client, session = filer
    doc = make_doc(session)

    def other_press_lands(self, name):
        OCRResult.objects.filter(document=doc).update(status=OCRStatus.PROCESSING)
        return True

    with (
        reads() as processor,
        patch(
            "django.core.files.storage.FileSystemStorage.exists",
            autospec=True,
            side_effect=other_press_lands,
        ),
    ):
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 409
    assert not processor.called
    assert not DebtInfo.objects.filter(session=session).exists()


def test_reread_of_a_gone_file_is_410(filer):
    client, session = filer
    doc = make_doc(session, file=False)

    with reads():
        assert client.post(f"/api/documents/{doc.id}/reread/").status_code == 410
    assert OCRResult.objects.get(document=doc).status == OCRStatus.FAILED


def test_reread_where_files_are_not_kept_is_410(filer, settings):
    client, session = filer
    settings.UPLOADS_PERSIST = False
    doc = make_doc(session)

    with reads():
        assert client.post(f"/api/documents/{doc.id}/reread/").status_code == 410


def test_a_stuck_row_is_listed_as_service_unavailable(filer):
    client, session = filer
    make_doc(session, status=OCRStatus.PROCESSING, age=600)
    make_doc(session, status=OCRStatus.PENDING, age=5)

    rows = {
        r["ocr_result"]["status"]: r["ocr_result"]
        for r in client.get(f"/api/documents/?session_id={session.id}").json()
    }

    assert rows["failed"]["failure_reason"] == "service_unavailable"
    assert rows["failed"]["unfinished"] is True
    assert rows["pending"]["unfinished"] is False  # a young row is still reading


def test_the_serializer_never_returns_error_message_or_provider_names(filer):
    client, session = filer
    doc = make_doc(session, status=OCRStatus.COMPLETED)
    OCRResult.objects.filter(document=doc).update(
        error_message="boom", ocr_provider="openrouter", extracted_data='{"x": "secret"}'
    )

    body = client.get(f"/api/documents/{doc.id}/").content.decode()

    assert "boom" not in body and "secret" not in body
    assert "openrouter" not in body and "error_message" not in body
    assert json.loads(body)["ocr_result"]["read_by"] == "ai"


def test_read_by_says_local_only_for_the_local_reader(filer):
    client, session = filer
    doc = make_doc(session, status=OCRStatus.COMPLETED)
    OCRResult.objects.filter(document=doc).update(ocr_provider="local")

    assert client.get(f"/api/documents/{doc.id}/").json()["ocr_result"]["read_by"] == "local"


def test_reread_is_throttled(filer):
    client, session = filer
    doc = make_doc(session, status=OCRStatus.COMPLETED)

    codes = [client.post(f"/api/documents/{doc.id}/reread/").status_code for _ in range(11)]

    assert codes[:10] == [400] * 10
    assert codes[10] == 429


# --- a worker that outlives its attempt ---


def test_an_old_worker_does_not_overwrite_a_newer_attempt(filer):
    _, session = filer
    doc = make_doc(session)
    newer = timezone.now() + timedelta(seconds=1)
    gate, entered = threading.Event(), threading.Event()

    worker = threading.Thread(target=views._run_processing, args=(doc.id,))
    with reads(gate=gate, entered=entered):
        worker.start()
        assert entered.wait(10)
        # A reread begins while the old worker is still inside its read.
        OCRResult.objects.filter(document=doc).update(
            processing_started_at=newer, unfinished=False, status=OCRStatus.PROCESSING
        )
        gate.set()
        worker.join(15)

    ocr = OCRResult.objects.get(document=doc)
    assert ocr.processing_started_at == newer
    assert ocr.status == OCRStatus.PROCESSING  # the old result was dropped
    assert not DebtInfo.objects.filter(session=session).exists()


# --- rows left stuck before processing_started_at existed (api-1) ---


def _stuck_before_the_column(session, *, uploaded_seconds_ago):
    """A row a killed worker left at processing before 0007: no start time, and an
    upload time from before the deploy."""
    doc = make_doc(session, status=OCRStatus.PROCESSING)
    OCRResult.objects.filter(document=doc).update(processing_started_at=None)
    UploadedDocument.objects.filter(pk=doc.pk).update(
        uploaded_at=timezone.now() - timedelta(seconds=uploaded_seconds_ago)
    )
    return doc


def test_a_row_stuck_before_the_start_time_existed_is_released_by_the_list(filer):
    client, session = filer
    doc = _stuck_before_the_column(session, uploaded_seconds_ago=86400)

    listed = client.get(f"/api/documents/?session_id={session.id}").json()

    ocr = listed[0]["ocr_result"]
    assert (ocr["status"], ocr["failure_reason"], ocr["unfinished"]) == (
        "failed",
        "service_unavailable",
        True,
    )
    assert OCRResult.objects.get(document=doc).status == OCRStatus.FAILED


def test_a_row_stuck_before_the_start_time_existed_is_released_by_retrieve(filer):
    client, session = filer
    doc = _stuck_before_the_column(session, uploaded_seconds_ago=86400)

    ocr = client.get(f"/api/documents/{doc.id}/").json()["ocr_result"]

    assert (ocr["status"], ocr["unfinished"]) == ("failed", True)


def test_a_row_stuck_before_the_start_time_existed_can_be_reread(filer):
    client, session = filer
    doc = _stuck_before_the_column(session, uploaded_seconds_ago=86400)

    with reads():
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 200
    assert OCRResult.objects.get(document=doc).status == OCRStatus.COMPLETED


def test_a_young_row_with_no_start_time_is_left_reading(filer):
    client, session = filer
    _stuck_before_the_column(session, uploaded_seconds_ago=5)

    listed = client.get(f"/api/documents/?session_id={session.id}").json()

    assert listed[0]["ocr_result"]["status"] == "processing"


# --- a worker that ends after its row was released (M6-5) ---


def _released_while_reading(doc):
    """What _release_stale writes, with the same start time the worker holds."""
    OCRResult.objects.filter(document=doc).update(
        status=OCRStatus.FAILED, failure_reason="service_unavailable", unfinished=True
    )


def test_a_worker_that_finishes_after_its_row_was_released_leaves_it_finished(filer):
    _, session = filer
    doc = make_doc(session)
    gate, entered = threading.Event(), threading.Event()

    worker = threading.Thread(target=views._run_processing, args=(doc.id,))
    with reads(gate=gate, entered=entered):
        worker.start()
        assert entered.wait(10)
        _released_while_reading(doc)
        gate.set()
        worker.join(15)

    ocr = OCRResult.objects.get(document=doc)
    assert (ocr.status, ocr.unfinished) == (OCRStatus.COMPLETED, False)


def test_a_worker_that_fails_after_its_row_was_released_leaves_it_finished(filer):
    _, session = filer
    doc = make_doc(session)
    gate, entered = threading.Event(), threading.Event()
    processor = MagicMock()

    def process(*args, **kwargs):
        entered.set()
        assert gate.wait(10)
        raise RuntimeError("SYNTHETIC TEST DOCUMENT failure")

    processor.process.side_effect = process
    worker = threading.Thread(target=views._run_processing, args=(doc.id,))
    with patch("apps.documents.views._get_processor", return_value=processor):
        worker.start()
        assert entered.wait(10)
        _released_while_reading(doc)
        gate.set()
        worker.join(15)

    ocr = OCRResult.objects.get(document=doc)
    assert (ocr.status, ocr.failure_reason, ocr.unfinished) == (
        OCRStatus.FAILED,
        "processing_error",
        False,
    )


def test_a_reread_of_a_released_row_starts_it_as_reading_not_unfinished(filer):
    # The row as the reread hands it to the worker, before the worker's first write: a
    # list read in another tab at that moment must not see processing and unfinished.
    client, session = filer
    doc = make_doc(session, age=600)
    OCRResult.objects.filter(document=doc).update(unfinished=True)
    seen = {}

    def worker(doc_id, deadline=None):
        row = OCRResult.objects.get(document_id=doc_id)
        seen["row"] = (row.status, row.unfinished)

    with patch("apps.documents.views._run_processing", worker):
        response = client.post(f"/api/documents/{doc.id}/reread/")

    assert response.status_code == 200
    assert seen["row"] == (OCRStatus.PROCESSING, False)
