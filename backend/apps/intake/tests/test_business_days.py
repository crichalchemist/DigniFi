"""The business-day rule Form 103A's dates are checked against.

The server and the browser (`businessDays.ts`) each carry the rule; one case file
holds both copies to the same answers.
"""

import json
from datetime import date

import pytest
from django.conf import settings

from apps.intake.business_days import holidays, next_business_day, why_not_business_day

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
YEARS = range(2026, 2036)


def _cases() -> dict:
    """The shared case file, read by path. Only compose's backend mount, which has no frontend,
    skips it; anywhere else a missing file fails, never an empty list (Ruling 4h-3)."""
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    case_file = FRONTEND / "pages" / "filingFee" / "businessDayCases.json"
    assert case_file.is_file(), case_file
    return json.loads(case_file.read_text())


def test_every_case_in_the_shared_file_reads_the_same_on_the_server():
    cases = _cases()
    for case in cases["why"]:
        expected = None if case["kind"] is None else (case["kind"], case["name"])
        assert why_not_business_day(date.fromisoformat(case["day"])) == expected, case
    for case in cases["next"]:
        assert next_business_day(date.fromisoformat(case["from"])).isoformat() == case["to"], case


def test_every_monday_holiday_falls_on_a_monday_and_thanksgiving_on_a_thursday():
    for year in YEARS:
        found = holidays(year)
        assert len(found) == 11, year
        by_name = {name: day for day, name in found.items()}
        for name in (
            "the Birthday of Martin Luther King, Jr.",
            "Washington's Birthday",
            "Memorial Day",
            "Labor Day",
            "Columbus Day",
        ):
            assert by_name[name].weekday() == 0, (year, name)
        assert by_name["Thanksgiving Day"].weekday() == 3, year


def test_every_years_holidays_are_the_shared_files():
    years = _cases()["years"]
    for year in YEARS:
        ours = {day.isoformat(): name for day, name in holidays(year).items()}
        assert ours == years[str(year)], year


def test_no_holiday_name_holds_a_curly_apostrophe():
    names = [name for year in YEARS for name in holidays(year).values()]
    assert not any("’" in name for name in names)
    assert "New Year's Day" in names
    assert "Washington's Birthday" in names
