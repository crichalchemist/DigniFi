"""The ordered list of readers under one deadline (spec §5, C1 to C3, C9).

Every reader here is a fake: no test calls a hosted model. Every document is synthetic.
"""

import os
from unittest.mock import patch

import fitz  # pymupdf
import httpx
import openai
import pytest

from apps.documents.models import DocumentType
from apps.documents.services.processor import DocumentProcessor, ExtractionResult
from apps.documents.services.providers.base import ModelRefused
from apps.documents.services.readers import Deadline, Slot, SlotMemory
from apps.documents.tests.builders import sdk_error, text_pdf

BILL = (
    '{"creditor_name": "SYNTHETIC TEST DOCUMENT Lakeshore Billing", "amount_owed": "125.00", '
    '"creditor_type": "medical", "confidence_score": 80}'
)
NOTHING = '{"creditor_name": null, "confidence_score": null}'
PHOTO = b"\xff\xd8\xff"
REQUEST = httpx.Request("POST", "https://example.invalid/v1")


def _status_error(cls, status, body=None):
    return cls(
        "provider text that must never be stored",
        response=httpx.Response(status, request=REQUEST),
        body=body,
    )


def outage():
    return _status_error(openai.InternalServerError, 500)


def out_of_billing():
    return sdk_error(429, {"error": {"code": "billing_not_active", "message": "x"}})


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class FakeProvider:
    """Stands in for a hosted provider: answers ``reply`` or raises ``error``."""

    def __init__(self, reply=BILL, error=None, spend=0.0, clock=None):
        self.reply = reply
        self.error = error
        self.spend = spend
        self.clock = clock
        self.calls = []
        self.remaining_at_start = []

    def extract(self, images, prompt, *, deadline=None):
        self.calls.append((images, prompt))
        if deadline is not None:
            self.remaining_at_start.append(deadline.remaining())
        if self.clock is not None:
            self.clock.now += self.spend
        if self.error is not None:
            raise self.error
        return self.reply

    def classify(self, image_data, prompt):  # pragma: no cover - abstract surface only
        raise NotImplementedError


class FakeLocal:
    def __init__(self, handles_images=True, fields=None):
        self.handles_images = handles_images
        self.fields = (
            {"creditor_name": "SYNTHETIC TEST DOCUMENT Local Co"} if fields is None else fields
        )
        self.calls = []

    def read(self, text, images, doc_type, budget):
        self.calls.append({"text": text, "images": images, "doc_type": doc_type, "budget": budget})
        return ExtractionResult(
            fields=self.fields, confidence={"overall": 50}, detected_type=doc_type
        )


def run(slots, *, local=None, data=PHOTO, mime="image/jpeg", memory=None, deadline=None):
    memory = memory if memory is not None else SlotMemory()
    deadline = deadline if deadline is not None else Deadline(25)
    processor = DocumentProcessor(slots, local, memory)
    return processor.process(data, mime, DocumentType.CREDITOR_BILL, deadline)


def test_slot_two_reads_when_slot_one_is_out_of_billing():
    one = FakeProvider(error=out_of_billing())
    two = FakeProvider()

    result = run([Slot("openai", one), Slot("openrouter", two)])

    assert result.reader == "openrouter"
    assert result.fields["creditor_name"].startswith("SYNTHETIC")
    assert two.calls == one.calls  # the same images and prompt


def test_a_refusal_never_reaches_the_next_company():
    one = FakeProvider(error=ModelRefused("finish_reason=content_filter refusal=absent"))
    two = FakeProvider()

    result = run([Slot("openai", one), Slot("openrouter", two)])

    assert two.calls == []
    assert result.failure == "processing_error"
    assert result.error


def test_a_second_key_of_the_same_company_is_tried_after_the_first_fails():
    memory = SlotMemory()
    one = FakeProvider(error=out_of_billing())
    two = FakeProvider()

    result = run([Slot("openai", one), Slot("openai", two)], memory=memory)

    assert len(two.calls) == 1
    assert result.reader == "openai"
    assert memory.is_open("1:openai") and not memory.is_open("2:openai")


def test_a_moderation_block_never_reaches_the_next_company_and_is_not_remembered():
    memory = SlotMemory()
    blocked = sdk_error(
        403,
        {
            "error": {
                "code": 403,
                "message": "provider text that must never be stored",
                "metadata": {"reasons": ["x"], "flagged_input": "SYNTHETIC TEST DOCUMENT"},
            }
        },
    )
    two = FakeProvider()

    result = run(
        [Slot("openrouter", FakeProvider(error=blocked)), Slot("openai", two)],
        local=FakeLocal(),
        memory=memory,
    )

    assert two.calls == []
    assert result.failure == "processing_error"
    assert result.error == "PermissionDeniedError"
    assert not memory.is_open("1:openrouter")


def test_a_gemini_slot_that_cannot_connect_hands_off_and_is_remembered():
    from apps.documents.services.providers.gemini import GeminiProvider

    memory = SlotMemory()
    unreachable = GeminiProvider("gemini-2.0-flash", "g-test", "http://127.0.0.1:9/", 2)
    two = FakeProvider()

    result = run([Slot("gemini", unreachable), Slot("openrouter", two)], memory=memory)

    assert result.reader == "openrouter"
    assert len(two.calls) == 1
    assert memory.is_open("1:gemini")


def test_a_hosted_answer_with_nothing_in_it_ends_the_list():
    one = FakeProvider(reply=NOTHING)
    two = FakeProvider()
    local = FakeLocal()

    result = run([Slot("openai", one), Slot("openrouter", two)], local=local)

    assert two.calls == [] and local.calls == []
    assert result.reader == "openai"
    assert result.failure == ""


def test_every_reader_down_is_service_unavailable():
    slots = [
        Slot("openai", FakeProvider(error=outage())),
        Slot("openrouter", FakeProvider(error=outage())),
    ]

    result = run(slots)

    assert result.failure == "service_unavailable"
    assert result.reader == "none"
    assert result.read_locally is False
    assert result.error == "openai:InternalServerError(500); openrouter:InternalServerError(500)"


def test_local_finding_nothing_after_hosted_failures_is_service_unavailable():
    local = FakeLocal(fields={"creditor_name": None})

    result = run([Slot("openai", FakeProvider(error=outage()))], local=local)

    assert local.calls
    assert result.failure == "service_unavailable"
    assert result.reader == "none"


def test_every_slot_skipped_and_no_local_is_service_unavailable():
    memory = SlotMemory()
    for key in ("1:openai", "2:openrouter"):
        memory.record(key, outage())
    one, two = FakeProvider(), FakeProvider()

    result = run([Slot("openai", one), Slot("openrouter", two)], memory=memory)

    assert one.calls == [] and two.calls == []
    assert result.failure == "service_unavailable"
    assert result.reader == "none"
    assert result.error == "openai:skipped(open); openrouter:skipped(open)"


def test_a_failed_slot_is_remembered_for_the_next_upload():
    memory = SlotMemory()
    one = FakeProvider(error=out_of_billing())
    slots = [Slot("openai", one), Slot("openrouter", FakeProvider())]

    run(slots, memory=memory)
    run(slots, memory=memory)

    assert len(one.calls) == 1


def test_an_open_slot_is_skipped_without_a_call():
    memory = SlotMemory()
    memory.record("1:openai", outage())
    one, two = FakeProvider(), FakeProvider()

    result = run([Slot("openai", one), Slot("openrouter", two)], memory=memory)

    assert one.calls == []
    assert result.reader == "openrouter"


class _TextLayerJVM:
    """Writes each page's text layer as markdown, as the real CLI does."""

    @staticmethod
    def convert(input_path, output_dir, **options):
        with fitz.open(input_path[0]) as doc:
            text = "\n\n".join(page.get_text().strip() for page in doc)
        with open(os.path.join(output_dir, "document.md"), "w") as f:
            f.write(text)


def test_a_text_pdf_is_read_locally_without_tesseract():
    pdf = text_pdf(
        [
            "SYNTHETIC TEST DOCUMENT Lakeshore Medical Billing\nPatient statement.",
            "Account 4417-2290\nBalance due: $1,284.50",
        ]
    )
    local = FakeLocal(handles_images=False)

    with patch("apps.documents.services.processor.opendataloader_pdf", _TextLayerJVM):
        result = run([], local=local, data=pdf, mime="application/pdf")

    assert len(local.calls) == 1
    call = local.calls[0]
    assert call["images"] == []
    assert "Lakeshore Medical Billing" in call["text"] and "Balance due: $1,284.50" in call["text"]
    assert result.reader == "local"
    assert result.read_locally is True
    assert result.fields["creditor_name"] == "SYNTHETIC TEST DOCUMENT Local Co"


def test_local_text_is_the_whole_text_layer_not_cut_at_4000_characters():
    long_page = "SYNTHETIC TEST DOCUMENT\n" + "\n".join(
        f"Line {n} of the statement" for n in range(400)
    )
    local = FakeLocal(handles_images=False)

    class WholeText:
        @staticmethod
        def convert(input_path, output_dir, **options):
            with open(os.path.join(output_dir, "document.md"), "w") as f:
                f.write(long_page)

    with patch("apps.documents.services.processor.opendataloader_pdf", WholeText):
        run([], local=local, data=text_pdf(["x"]), mime="application/pdf")

    assert len(long_page) > 4000
    assert local.calls[0]["text"] == long_page


def test_local_reads_when_both_slots_fail():
    local = FakeLocal()
    slots = [
        Slot("openai", FakeProvider(error=outage())),
        Slot("openrouter", FakeProvider(error=outage())),
    ]

    result = run(slots, local=local)

    assert result.reader == "local"
    assert result.read_locally is True
    assert result.failure == ""


def test_a_hung_slot_hands_off_inside_the_budget():
    # Each hosted call spends 8 s on a 25 s deadline. Four slots would start at 25, 17, 9
    # and 1 s remaining: the fourth must not start (M1-1: under 4 s, no hosted call), and
    # the local reader still runs with what is left.
    clock = FakeClock()
    deadline = Deadline(25, clock)
    hung = [
        FakeProvider(error=openai.APITimeoutError(request=REQUEST), spend=8, clock=clock)
        for _ in range(4)
    ]
    local = FakeLocal()

    result = run(
        [Slot(f"slot{n}", provider) for n, provider in enumerate(hung)],
        local=local,
        deadline=deadline,
    )

    assert [len(provider.calls) for provider in hung] == [1, 1, 1, 0]
    started = [r for provider in hung for r in provider.remaining_at_start]
    assert started and min(started) >= 4
    assert local.calls and local.calls[0]["budget"] == pytest.approx(0, abs=1e-9)
    assert result.reader == "local"


def test_the_local_reader_gets_the_time_left_less_three_seconds():
    clock = FakeClock()
    local = FakeLocal()

    run([], local=local, deadline=Deadline(25, clock))

    assert local.calls[0]["budget"] == pytest.approx(22)


def test_no_readers_at_all_is_no_reader():
    result = run([])

    assert result.failure == "no_reader"
    assert result.reader == "none"


def test_a_photo_with_only_a_text_pdf_reader_is_no_reader():
    result = run([], local=FakeLocal(handles_images=False), data=PHOTO, mime="image/jpeg")

    assert result.failure == "no_reader"


def test_a_non_json_hosted_reply_is_a_processing_error_not_a_fall_through():
    one = FakeProvider(reply="not json")
    two = FakeProvider()

    result = run([Slot("openai", one), Slot("openrouter", two)])

    assert two.calls == []
    assert result.failure == ""
    assert "not valid JSON" in result.error
