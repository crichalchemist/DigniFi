import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from pydantic import ValidationError
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.viewsets import ViewSet

from apps.documents.models import (
    DocumentType,
    OCRFailureReason,
    OCRResult,
    OCRStatus,
    UploadedDocument,
)
from apps.documents.schemas.credit_report import CreditReportExtraction
from apps.documents.schemas.paystub import PayStubExtraction
from apps.documents.services.aggregator import AggregateIngestionService
from apps.documents.services.draft_debt import DraftDebtCreator
from apps.documents.services.processor import DocumentProcessor, ExtractionResult
from apps.documents.services.readers import Deadline, build_readers
from apps.intake.locking import lock_session
from apps.intake.models import IntakeSession

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp"}


def _get_processor() -> DocumentProcessor:
    slots, local = build_readers()
    return DocumentProcessor(slots, local)


def _record_findings(doc: UploadedDocument, result: ExtractionResult) -> int | None:
    """Store what a scan found. None when it found nothing the filer can use, else the
    number of draft debts it added.

    Empty means unread, judged per type: a bill needs a creditor name, a pay stub read
    locally needs an employer name (a hosted one must pass PayStubExtraction: gross pay
    and both pay-period dates required, the check the income aggregate applies), and a
    credit report needs one readable account. Other types are not judged and count as read.

    A draft debt or pay-stub figures change the intake, so they reopen a completed one.
    """
    if doc.document_type == DocumentType.CREDITOR_BILL:
        if DraftDebtCreator().create_from_result(result, doc.session, doc) is None:
            return None
        doc.session.reopen()
        return 1
    if doc.document_type == DocumentType.PAY_STUB:
        if result.read_locally:
            employer = result.fields.get("employer_name")
            if not (isinstance(employer, str) and employer.strip()):
                return None
        else:
            try:
                PayStubExtraction.model_validate(result.fields)
            except ValidationError:
                return None
        doc.session.reopen()
        return 0
    if doc.document_type == DocumentType.CREDIT_REPORT:
        report = CreditReportExtraction.model_validate(result.fields)
        if not report.tradelines:
            return None
        # A report whose accounts are all paid off is read, and adds no debts.
        created = DraftDebtCreator().create_from_credit_report(report, doc.session, doc)
        if created:
            doc.session.reopen()
        return len(created)
    return 0


class _Superseded(Exception):
    """A newer attempt (a reread) owns the row, so this worker's result is dropped."""


# The columns this worker's final write sets, conditional on its own attempt. Never
# `processing_started_at`, which belongs to whichever attempt started last. `unfinished` is
# written False: a row released while this attempt read it has finished after all (M6-5).
_RESULT_FIELDS = (
    "status",
    "failure_reason",
    "error_message",
    "extracted_data",
    "confidence_scores",
    "overall_confidence",
    "ocr_provider",
    "processing_duration",
    "incomplete",
    "drafts_added",
    "unfinished",
)


def _run_processing(doc_id: int, deadline: Deadline | None = None) -> None:
    deadline = deadline or Deadline(settings.OCR_DEADLINE_SECONDS)
    started = time.perf_counter()
    attempt = None  # this worker's processing_started_at, once the row is read
    has_attempt = False
    reader = ""  # the reader known so far, for a failure before the result is stored
    try:
        doc = UploadedDocument.objects.select_related("session").get(pk=doc_id)
        ocr = OCRResult.objects.get(document=doc)
        attempt, has_attempt = ocr.processing_started_at, True
        # A reread never keeps the last attempt's outcome.
        ocr.status = OCRStatus.PROCESSING
        ocr.failure_reason = ""
        ocr.error_message = ""
        ocr.incomplete = False
        ocr.drafts_added = 0
        ocr.unfinished = False
        ocr.save(
            update_fields=[
                "status",
                "failure_reason",
                "error_message",
                "incomplete",
                "drafts_added",
                "unfinished",
            ]
        )

        file_bytes = doc.file.read()
        processor = _get_processor()
        result = processor.process(file_bytes, doc.mime_type, doc.document_type, deadline)
        reader = result.reader
        ocr.ocr_provider = result.reader or "none"
        ocr.processing_duration = time.perf_counter() - started
        ocr.incomplete = result.incomplete

        # The findings are intake data, so their writes lock the session (DIG-188): only
        # here, after the call to the hosted model, and only on this worker thread. The
        # upload request waits for this thread, so a lock taken there would deadlock.
        with transaction.atomic():
            lock_session(doc.session_id)
            if result.error:
                ocr.status = OCRStatus.FAILED
                ocr.failure_reason = result.failure or OCRFailureReason.PROCESSING_ERROR
                ocr.error_message = result.error
                ocr.extracted_data = "{}"
                ocr.overall_confidence = 0
            else:
                ocr.extracted_data = json.dumps(result.fields)
                ocr.confidence_scores = result.confidence
                ocr.overall_confidence = result.confidence.get("overall", 0)
                added = _record_findings(doc, result)
                if added is not None:
                    ocr.status = OCRStatus.COMPLETED
                    ocr.drafts_added = added
                else:
                    ocr.status = OCRStatus.FAILED
                    ocr.failure_reason = OCRFailureReason.NOTHING_FOUND

            # Conditional on this attempt: a reread that began since owns the row, and this
            # worker's findings (drafts included, rolled back with the block) are dropped.
            written = OCRResult.objects.filter(pk=ocr.pk, processing_started_at=attempt).update(
                **{name: getattr(ocr, name) for name in _RESULT_FIELDS}
            )
            if not written:
                raise _Superseded

            if ocr.status == OCRStatus.COMPLETED:
                try:
                    # Its own savepoint: recalculate logs and swallows its errors, and on
                    # Postgres one failed statement would otherwise roll the findings back.
                    with transaction.atomic():
                        AggregateIngestionService.recalculate(doc.session_id)
                except Exception as exc:
                    logger.warning("Recalculate failed for doc %s: %s", doc_id, type(exc).__name__)

    except _Superseded:
        logger.warning("Result for document %s dropped: a newer read owns it", doc_id)
    except Exception as exc:
        # Type only, no traceback: logs reach Sentry, and exception text can quote filer data.
        logger.error("Processing failed for document %s: %s", doc_id, type(exc).__name__)
        try:
            rows = OCRResult.objects.filter(document_id=doc_id)
            if has_attempt:
                rows = rows.filter(processing_started_at=attempt)
            # The class name only: a pydantic error's text quotes the document's values.
            rows.update(
                status=OCRStatus.FAILED,
                failure_reason=OCRFailureReason.PROCESSING_ERROR,
                error_message=type(exc).__name__,
                unfinished=False,
                ocr_provider=reader or "none",
                processing_duration=time.perf_counter() - started,
            )
        except Exception:
            pass


class RereadThrottle(UserRateThrottle):
    scope = "reread"


def _release_stale(rows) -> None:
    """A row still pending or processing past the deadline plus 30 s lost its worker.
    One conditional update per call, so a row a reread just restarted is left alone (C4).

    A row stuck before 0007 has no start time, so its upload time stands in for it.
    """
    cutoff = timezone.now() - timedelta(seconds=settings.OCR_DEADLINE_SECONDS + 30)
    rows.filter(
        Q(processing_started_at__lt=cutoff)
        | Q(processing_started_at__isnull=True, document__uploaded_at__lt=cutoff),
        status__in=[OCRStatus.PENDING, OCRStatus.PROCESSING],
    ).update(
        status=OCRStatus.FAILED,
        failure_reason=OCRFailureReason.SERVICE_UNAVAILABLE,
        unfinished=True,
    )


_PASSES_TO = {"openai/": "OpenAI", "google/": "Google", "anthropic/": "Anthropic"}
_COMPANY = {"openai": "OpenAI", "gemini": "Google", "openrouter": "OpenRouter"}


class DocumentViewSet(ViewSet):
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if getattr(self, "action", None) == "reread":
            return [RereadThrottle()]
        return super().get_throttles()

    def readers(self, request):
        """What reads uploads, as configuration only: no key, URL or per-row provider."""
        slots, local = build_readers()
        hosted = []
        for slot in slots:
            entry = {"company": _COMPANY[slot.name]}
            if slot.name == "openrouter":
                model = getattr(slot.provider, "model", "")
                entry["passes_to"] = next(
                    (who for prefix, who in _PASSES_TO.items() if model.startswith(prefix)),
                    "another AI company",
                )
            hosted.append(entry)
        if local is None:
            local_value = False
        else:
            local_value = "full" if local.handles_images else "text_pdf"
        return Response(
            {"hosted": hosted, "local": local_value, "persist": settings.UPLOADS_PERSIST}
        )

    def reread(self, request, pk=None):
        deadline = Deadline(settings.OCR_DEADLINE_SECONDS)
        try:
            doc = UploadedDocument.objects.select_related("ocr_result").get(
                pk=pk, session__user=request.user
            )
        except UploadedDocument.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        rows = OCRResult.objects.filter(pk=doc.ocr_result.pk)
        _release_stale(rows)
        ocr = rows.get()
        if ocr.status in (OCRStatus.PENDING, OCRStatus.PROCESSING):
            return Response({"error": "Still reading."}, status=status.HTTP_409_CONFLICT)
        if not (
            ocr.status == OCRStatus.FAILED
            and ocr.failure_reason == OCRFailureReason.SERVICE_UNAVAILABLE
        ):
            return Response({"error": "Not a read to repeat."}, status=status.HTTP_400_BAD_REQUEST)
        if not settings.UPLOADS_PERSIST or not (
            doc.file and doc.file.storage.exists(doc.file.name)
        ):
            return Response({"error": "The file is gone."}, status=status.HTTP_410_GONE)

        moved = rows.filter(
            status=OCRStatus.FAILED, failure_reason=OCRFailureReason.SERVICE_UNAVAILABLE
        ).update(
            status=OCRStatus.PROCESSING, processing_started_at=timezone.now(), unfinished=False
        )
        if not moved:
            # Another request got there first.
            now_status = rows.values_list("status", flat=True).get()
            code = (
                status.HTTP_409_CONFLICT
                if now_status in (OCRStatus.PENDING, OCRStatus.PROCESSING)
                else status.HTTP_400_BAD_REQUEST
            )
            return Response({"error": "Not a read to repeat."}, status=code)

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(_run_processing, doc.id, deadline)

        doc = UploadedDocument.objects.select_related("ocr_result").get(pk=doc.pk)
        return Response(_serialize_doc(doc))

    @action(detail=False, methods=["post"], url_path="upload")
    def upload(self, request):
        deadline = Deadline(settings.OCR_DEADLINE_SECONDS)  # counted from request arrival
        file = request.FILES.get("file")
        document_type = request.data.get("document_type")
        session_id = request.data.get("session_id")

        if not file or not document_type or not session_id:
            return Response(
                {"error": "file, document_type, and session_id are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if file.content_type not in ALLOWED_MIME_TYPES:
            return Response(
                {"error": f"Unsupported file type: {file.content_type}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            intake_session = IntakeSession.objects.get(pk=session_id, user=request.user)
        except IntakeSession.DoesNotExist:
            return Response({"error": "Session not found"}, status=status.HTTP_404_NOT_FOUND)

        doc = UploadedDocument.objects.create(
            session=intake_session,
            uploaded_by=request.user,
            document_type=document_type,
            user_declared_type=document_type,
            original_filename=file.name,
            file_size=file.size,
            mime_type=file.content_type,
            file=file,
        )
        OCRResult.objects.create(
            document=doc,
            status=OCRStatus.PENDING,
            ocr_provider="pending",
            processing_started_at=timezone.now(),
            extracted_data="{}",
            confidence_scores={},
            overall_confidence=0,
        )

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(_run_processing, doc.id, deadline)

        return Response({"id": doc.id, "status": "processing"}, status=status.HTTP_202_ACCEPTED)

    def list(self, request):
        session_id = request.query_params.get("session_id")
        if not session_id:
            return Response({"error": "session_id required"}, status=status.HTTP_400_BAD_REQUEST)
        _release_stale(
            OCRResult.objects.filter(
                document__session_id=session_id, document__session__user=request.user
            )
        )
        docs = (
            UploadedDocument.objects.filter(session_id=session_id, session__user=request.user)
            .select_related("ocr_result")
            .order_by("-uploaded_at")
        )
        return Response([_serialize_doc(d) for d in docs])

    def retrieve(self, request, pk=None):
        try:
            doc = UploadedDocument.objects.select_related("ocr_result").get(
                pk=pk, session__user=request.user
            )
        except UploadedDocument.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        _release_stale(OCRResult.objects.filter(document_id=doc.pk))
        doc = UploadedDocument.objects.select_related("ocr_result").get(pk=doc.pk)
        return Response(_serialize_doc(doc))

    @action(detail=True, methods=["post"], url_path="validate")
    @transaction.atomic
    def validate(self, request, pk=None):
        try:
            doc = UploadedDocument.objects.select_related("ocr_result", "session").get(
                pk=pk, session__user=request.user
            )
        except UploadedDocument.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        fields = request.data.get("fields", {})
        draft_fields = {k: v for k, v in fields.items() if k in ("creditor_name", "amount_owed")}
        if "amount_owed" in draft_fields:
            # Amounts are readable on every session read, and DecimalField(12, 2) cannot
            # represent a wider value, so refuse it here before anything is written.
            try:
                draft_fields["amount_owed"] = serializers.DecimalField(
                    max_digits=12, decimal_places=2, min_value=Decimal("0")
                ).run_validation(draft_fields["amount_owed"])
            except serializers.ValidationError as exc:
                return Response({"amount_owed": exc.detail}, status=status.HTTP_400_BAD_REQUEST)

        if "creditor_name" in draft_fields:
            # The column is ciphertext now, so the width that bounds a rollback lives here.
            try:
                draft_fields["creditor_name"] = serializers.CharField(
                    max_length=255
                ).run_validation(draft_fields["creditor_name"])
            except serializers.ValidationError as exc:
                return Response({"creditor_name": exc.detail}, status=status.HTTP_400_BAD_REQUEST)

        # A correction changes the draft debt and the pay-stub figures (DIG-188).
        lock_session(doc.session_id)
        ocr = doc.ocr_result
        ocr.refresh_from_db()  # the findings as stored once the lock is held
        existing = json.loads(ocr.extracted_data or "{}")
        existing.update(fields)
        ocr.extracted_data = json.dumps(existing)
        ocr.user_validated = True
        ocr.validation_changes = list(fields.keys())
        ocr.save()

        if doc.document_type == DocumentType.CREDITOR_BILL:
            doc.draft_debts.filter(is_draft=True).update(**draft_fields)
        # A bill's draft debt and a pay stub's figures are intake data.
        if doc.document_type in (DocumentType.CREDITOR_BILL, DocumentType.PAY_STUB):
            doc.session.reopen()

        try:
            with transaction.atomic():  # its own savepoint, as in _run_processing
                AggregateIngestionService.recalculate(doc.session_id)
        except Exception as exc:
            logger.warning("Recalculate failed on validate for doc %s: %s", pk, type(exc).__name__)

        return Response(_serialize_ocr(ocr))


def _serialize_doc(doc: UploadedDocument) -> dict:
    result = {
        "id": doc.id,
        "document_type": doc.document_type,
        "original_filename": doc.original_filename,
        "uploaded_at": doc.uploaded_at.isoformat(),
        "ocr_result": None,
    }
    if hasattr(doc, "ocr_result") and doc.ocr_result is not None:
        result["ocr_result"] = _serialize_ocr(doc.ocr_result)
    return result


def _serialize_ocr(ocr: OCRResult) -> dict:
    # Never error_message (operations text) or extracted_data (decrypted PII): the
    # upload page reads only status and failure_reason.
    read = ocr.status == OCRStatus.COMPLETED or (
        ocr.status == OCRStatus.FAILED and ocr.failure_reason == OCRFailureReason.NOTHING_FOUND
    )
    return {
        "status": ocr.status,
        "failure_reason": ocr.failure_reason,
        "confidence_scores": ocr.confidence_scores,
        "overall_confidence": float(ocr.overall_confidence),
        "user_validated": ocr.user_validated,
        "read_by": ("local" if ocr.ocr_provider == "local" else "ai") if read else None,
        "incomplete": ocr.incomplete,
        "drafts_added": ocr.drafts_added,
        "unfinished": ocr.unfinished,
    }
