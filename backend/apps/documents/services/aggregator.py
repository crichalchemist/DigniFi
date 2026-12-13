import json
import logging
from decimal import Decimal

from apps.documents.models import DocumentType, IngestedAggregate, OCRResult, OCRStatus

logger = logging.getLogger(__name__)


class AggregateIngestionService:
    @classmethod
    def recalculate(cls, session_id: int) -> None:
        try:
            results = list(
                OCRResult.objects.filter(
                    document__session_id=session_id, status=OCRStatus.COMPLETED
                ).select_related("document")
            )

            # Group by document type
            by_type = {}
            for res in results:
                by_type.setdefault(res.document.document_type, []).append(res)

            # Recalculate each type
            if DocumentType.PAY_STUB in by_type:
                cls._calc_paystubs(session_id, by_type[DocumentType.PAY_STUB])
            else:
                IngestedAggregate.objects.filter(
                    session_id=session_id, ingest_key__startswith="paystub."
                ).delete()

        except Exception as exc:
            # Type only, no traceback: logs reach Sentry, and exception text can quote pay figures.
            logger.error(
                "Failed to recalculate ingestion aggregates for session %s: %s",
                session_id,
                type(exc).__name__,
            )

    @classmethod
    def _calc_paystubs(cls, session_id: int, results: list[OCRResult]) -> None:
        from apps.documents.schemas.paystub import PayStubExtraction

        total_monthly_gross = Decimal("0")
        valid_stubs = 0

        # The employer hint comes from the latest-uploaded completed stub that names one,
        # whether or not that stub has the figures the gross needs (a local read has none).
        employer_name = ""
        for ocr in sorted(results, key=lambda r: r.document.uploaded_at, reverse=True):
            try:
                named = json.loads(ocr.extracted_data or "{}").get("employer_name")
            except (ValueError, AttributeError):
                continue
            if isinstance(named, str) and named.strip():
                employer_name = named.strip()
                break

        for ocr in results:
            try:
                data = json.loads(ocr.extracted_data or "{}")
                parsed = PayStubExtraction(**data)

                days = (parsed.pay_period_end - parsed.pay_period_start).days + 1
                if days <= 0:
                    continue

                daily_gross = parsed.gross_pay / Decimal(str(days))
                monthly_gross = daily_gross * Decimal("30.41667")

                total_monthly_gross += monthly_gross
                valid_stubs += 1
            except Exception as e:
                # The exception text quotes the pay-stub values; log only its class.
                logger.warning(
                    "Skipping invalid paystub OCRResult %s (%s)", ocr.id, type(e).__name__
                )

        if valid_stubs > 0:
            avg_monthly_gross = (total_monthly_gross / Decimal(str(valid_stubs))).quantize(
                Decimal("0.01")
            )
            IngestedAggregate.objects.update_or_create(
                session_id=session_id,
                ingest_key="paystub.gross",
                defaults={"value": str(avg_monthly_gross)},
            )
        else:
            IngestedAggregate.objects.filter(
                session_id=session_id, ingest_key="paystub.gross"
            ).delete()

        if employer_name:
            IngestedAggregate.objects.update_or_create(
                session_id=session_id,
                ingest_key="paystub.employer_name",
                defaults={"value": employer_name},
            )
        else:
            IngestedAggregate.objects.filter(
                session_id=session_id, ingest_key="paystub.employer_name"
            ).delete()
