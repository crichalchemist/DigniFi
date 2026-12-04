"""Form 103A's payment schedule, checked on the server (forms step 4h).

Business intent: the fee page, the filing-fee PUT and Form 103A's own refusal judge a schedule
alike, in the form's order, so a filer never reads one reason beside a row and another on the
form's card. One case file, run here and by the page's copy (installmentGaps.test.ts), holds the
two checks to the same filled sentences.
"""

import json
from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings

from apps.districts.dated_tables import fill_date
from apps.intake.installments import InstallmentGap, money, schedule_gaps

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"


def _cases() -> dict:
    """The shared case file, read by path. Only compose's backend mount, which has no frontend,
    skips it; anywhere else a missing file fails, never an empty list (Ruling 4h-3)."""
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    case_file = FRONTEND / "pages" / "filingFee" / "installmentGapCases.json"
    assert case_file.is_file(), case_file
    return json.loads(case_file.read_text())


def h5_rows(person: str) -> list[dict[str, str]]:
    """H5's schedule for `person` ("Andrés" or "DeShawn") as the case file spells it, for a test
    that runs on the case's own day (the pinned fill date, Friday 2026-10-16). The seed's and
    Form 103A's tests read the rows here rather than retype them (PF-85)."""
    (case,) = [c for c in _cases()["cases"] if c["name"].startswith(f"H5: {person}'s schedule")]
    assert case["fill_date"] == fill_date().isoformat(), case["name"]
    return case["rows"]


def test_every_schedule_case_gives_the_same_gaps_on_the_server():
    cases = _cases()["cases"]
    assert cases
    for case in cases:
        fee = Decimal(case["fee"]) if case["fee"] is not None else None
        found = schedule_gaps(case["rows"], date.fromisoformat(case["fill_date"]), fee)
        assert found == [InstallmentGap(g["row"], g["message"]) for g in case["gaps"]], case["name"]


def test_the_blank_row_table_is_the_pages_alone():
    # Browser-only (PF-82): the page drops an all-blank row before it sends (sentInstallments),
    # and installmentGaps.test.ts runs this table. The server keeps no drop rule: it checks every
    # row it gets, so an API client's blank row meets "Type an amount for payment 1." (the case
    # "a blank row an API client sends is checked as sent", and the PUT tests). This only proves
    # the table is there for the page to run.
    blank_rows = _cases()["blank_rows"]
    assert {entry["blank"] for entry in blank_rows} == {True, False}


def test_money_reads_as_the_filer_reads_it():
    assert money(Decimal("338")) == "$338.00"
    assert money(Decimal("1253")) == "$1,253.00"
