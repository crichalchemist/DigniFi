"""The fee page's sentences and ticks, shared by the server and the page (forms step 4h).

Business intent: a sentence the server sends back to the fee page is the page's own approved
sentence, word for word, so a refusal never reads differently from what the page shows beside
the box. The page offers exactly the ticks the server stores, so no tick a filer chooses is
refused or lost.
"""

import re

import pytest
from django.conf import settings

from apps.districts import fee_schedule
from apps.intake import installments, serializers

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
# Form 103A's schedule sentences the page shows beside a row (OC §2.3).
SCHEDULE_SENTENCES = (
    "FEE_ROW_AMOUNT_MISSING",
    "FEE_ROW_AMOUNT_SHAPE",
    "FEE_ROW_AMOUNT_ZERO",
    "FEE_ROW_WHEN_MISSING",
    "FEE_ROW_DATE_MISSING",
    "FEE_ROW_DATE_SHAPE",
    "FEE_ROW_DATE_PAST",
    "FEE_ROW_DATE_LATE",
    "FEE_BUSINESS_DAY_WEEKEND",
    "FEE_BUSINESS_DAY_HOLIDAY",
    "FEE_BUSINESS_DAY_OBSERVED",
    "FEE_TOTAL_NOT_FEE",
)


def _source(*parts: str) -> str:
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    return FRONTEND.joinpath(*parts).read_text()


def _copy_sentence(name: str) -> str:
    """A sentence from the page's copy.ts."""
    found = re.search(
        rf"export const {name} =\s*(['\"])(.*?)\1;", _source("constants", "copy.ts"), re.DOTALL
    )
    assert found, name
    return found.group(2)


def _union(name: str) -> list[str]:
    """The values of a string union in types/api.ts, in the order written."""
    found = re.search(rf"^export type {name} = ([^;]+);", _source("types", "api.ts"), re.M)
    assert found, name
    return re.findall(r"'(\w+)'", found.group(1))


def test_the_servers_fee_sentences_are_the_pages():
    assert serializers.FEE_AMOUNT_SHAPE == _copy_sentence("FEE_AMOUNT_SHAPE")
    # One approved sentence under two names (OC §2.2): the server's NO_FILING_FEE is the
    # page's FEE_NO_FEE.
    assert fee_schedule.NO_FILING_FEE == _copy_sentence("FEE_NO_FEE")
    for name in SCHEDULE_SENTENCES:
        assert getattr(installments, name) == _copy_sentence(name), name


def test_the_pages_tick_values_are_the_servers():
    fields = serializers.FilingFeeSerializer().fields
    for name in ("paid_whom", "promised_whom", "someone_paid_whom"):
        assert _union("ServiceChoice") == list(fields[name].child.choices), name
    assert _union("PayerChoice") == list(fields["someone_paid_by"].child.choices)
