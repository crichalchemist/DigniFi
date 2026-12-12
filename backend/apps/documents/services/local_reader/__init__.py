"""The no-AI reader: Tesseract for images, fail-closed rules for the text."""

from apps.documents.models import DocumentType
from apps.documents.services.processor import ExtractionResult

from .bill import read_bill
from .credit_report import read_credit_report
from .labels import plain_text
from .ocr import ocr_images
from .paystub import read_paystub

__all__ = ["LocalReader", "ocr_images", "read_bill", "read_credit_report", "read_paystub"]


class LocalReader:
    """Reads bills, credit reports and the employer on a pay stub. With
    ``handles_images`` False it reads a text layer only and never starts Tesseract."""

    def __init__(self, handles_images: bool):
        self.handles_images = handles_images

    def read(
        self, text: str, images: list[bytes], doc_type: str, budget: float
    ) -> ExtractionResult:
        all_read = True
        if not text.strip() and images and self.handles_images:
            text, all_read = ocr_images(images, budget)
        text = plain_text(text)
        fields: dict = {}
        incomplete = False
        if doc_type == DocumentType.CREDITOR_BILL:
            fields = read_bill(text)
            if not fields["creditor_name"]:
                fields = {}  # no creditor, no bill: the amount alone is unread
        elif doc_type == DocumentType.CREDIT_REPORT:
            fields, incomplete = read_credit_report(text)
            # A page left unread (a timeout, a failed page) may hold accounts.
            incomplete = incomplete or not all_read
        elif doc_type == DocumentType.PAY_STUB:
            fields = read_paystub(text)
        return ExtractionResult(
            fields=fields,
            detected_type=doc_type,
            reader="local",
            incomplete=incomplete,
            read_locally=True,
        )
