"""
What Form 107 lines 1 to 12 print from the filer's own answers (forms step 4f-ii, Task 2).

Business intent: the Statement of Financial Affairs is sworn. Each box prints only what the filer
gave: a line left unanswered ticks neither box, never a No the filer didn't give; rows given under
a No, or under a line 6 question the filer no longer sees, print nowhere; a figure prints only to
the cent and only when typed as one; and the year beside line 4's and line 5's figures is the year
they were entered for, whatever the date the form is printed. Every row past the form's boxes goes
on the line's own attached sheet, numbered by the line, so nothing the filer listed is dropped,
and the form's own "Did you attach additional pages?" (check29) says Yes exactly when a sheet goes
with it (Task 3). Every session here is synthetic, and every form is drawn with fill() and read
back from the page.
"""

import importlib.util
import json
import re
from datetime import date
from decimal import Decimal

import fitz
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.districts.models import District
from apps.forms.field_index import export_state, load_index, option_text
from apps.forms.models import GeneratedForm
from apps.forms.registry import build_parts
from apps.forms.schema import load_schema
from apps.forms.services.answer_records import record_value
from apps.forms.services.fill_resolver import _key
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.forms.services.sheets import plan_sheet, sheet_spec
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.models import DebtorInfo, IncomeInfo, IntakeSession, PropertyAffairsAnswers
from apps.intake.tests.builders import (
    answer_claims,
    answer_financial_affairs,
    answer_household,
    answer_petition,
    answer_property_affairs,
)

User = get_user_model()

TEMPLATE = "b_107_0425-form.pdf"

# A row of each list that prints in every one of its group's boxes.
L2_ROW = {
    "street": "1 Demo Street",
    "street_2": "Apt 2",
    "city": "Demoville",
    "state": "IL",
    "zip": "60601",
    "from": "01/01/2024",
    "to": "12/31/2024",
}
L5_ROW = {"source": "Demo rent", "amount": "50"}
L6_ROW = {"name": "Demo Creditor", "date_1": "09/01/2026", "paid": "700", "car": "yes"}
L7_ROW = {"name": "Demo Insider", "date_1": "09/01/2026", "paid": "700", "reason": "Demo loan"}
L9_ROW = {"case_title": "Demo Bank v. Demo Filer", "status": "pending"}
L10_ROW = {
    "name": "Demo Bank",
    "property": "Demo car",
    "date": "05/01/2026",
    "value": "3000",
    "repossessed": "yes",
}
L11_ROW = {
    "name": "Demo Bank",
    "action": "Took money from my account",
    "date": "05/01/2026",
    "amount": "100",
    "last_4": "1234",
}
# Lines 13-19: each row fills every required group of its line (D§5.2), a text cell first.
L13_ROW = {
    "description": "Demo bicycle",
    "name": "Demo Friend",
    "relationship": "Friend",
    "date_1": "03/04/2025",
    "value_1": "700",
}
L14_ROW = {
    "description": "Demo clothes",
    "name": "Demo Shelter",
    "date_1": "05/06/2025",
    "value_1": "650",
}
L15_ROW = {"description": "Demo laptop stolen from car", "date": "02/03/2026", "value": "800"}
L16_ROW = {"name": "Demo Credit Counseling", "date_1": "09/25/2026", "amount_1": "25"}
L17_ROW = {"name": "Demo Debt Help", "date_1": "01/02/2026", "amount_1": "40"}
L18_ROW = {"name": "Demo Buyer", "description": "Demo truck, $2,000", "date": "04/05/2025"}
# Line 19's trust name runs past its first box, so both of its boxes print (R-11, Ruling T3-MIN).
L19_ROW = {
    "trust": "Demo Family Revocable Living Trust dated June 7, 2020",
    "description": "Demo cabin",
    "date": "06/07/2020",
}

# group → (its line's answer key, its list, its capacity on the form, a row, the line of its
# first sheet row: the form's line, then the row's place in the line's list).
GROUPS = {
    "f107_l2": ("l2_answer", "l2_rows", 2, L2_ROW, "2.3"),
    "f107_l5_current": ("l5_answer", "l5_current_rows", 3, L5_ROW, "5.4"),
    "f107_l5_last": ("l5_answer", "l5_last_rows", 3, L5_ROW, "5.4"),
    "f107_l5_prior": ("l5_answer", "l5_prior_rows", 3, L5_ROW, "5.4"),
    "f107_l6": ("l6_answer", "l6_rows", 3, L6_ROW, "6.4"),
    "f107_l7": ("l7_answer", "l7_rows", 2, L7_ROW, "7.3"),
    "f107_l8": ("l8_answer", "l8_rows", 2, L7_ROW, "8.3"),
    "f107_l9": ("l9_answer", "l9_rows", 2, L9_ROW, "9.3"),
    "f107_l10": ("l10_answer", "l10_rows", 2, L10_ROW, "10.3"),
    "f107_l11": ("l11_answer", "l11_rows", 1, L11_ROW, "11.2"),
    "f107_l13": ("l13_answer", "l13_rows", 2, L13_ROW, "13.3"),
    "f107_l14": ("l14_answer", "l14_rows", 1, L14_ROW, "14.2"),
    "f107_l15": ("l15_answer", "l15_rows", 1, L15_ROW, "15.2"),
    "f107_l16": ("l16_answer", "l16_rows", 2, L16_ROW, "16.3"),
    "f107_l17": ("l17_answer", "l17_rows", 1, L17_ROW, "17.2"),
    "f107_l18": ("l18_answer", "l18_rows", 2, L18_ROW, "18.3"),
    "f107_l19": ("l19_answer", "l19_rows", 1, L19_ROW, "19.2"),
}
# The groups of lines 13-28 placed so far, each saved through PropertyAffairsAnswers (4g-ii Task 3;
# Tasks 4 and 5 add theirs). A literal list, so a group missing from the schema fails its tests.
PART_2_GROUPS = ["f107_l13", "f107_l14", "f107_l15", "f107_l16", "f107_l17", "f107_l18", "f107_l19"]
# A stored cell the form prints in two boxes, each bound to its own computed half (R-11).
SPLIT_CELLS = {"trust": ("trust_1", "trust_2")}

# R-35's ordinary values: what a filer ordinarily types in each cell, so every sheet column is
# wide enough for a row of them. A prefixed cell (access_street) takes the name after its first _.
ORDINARY_CELLS = {
    "name": "Demo Credit Counseling",
    "trust": "Demo Family Trust",
    "street": "1418 Marquette Ave Apt 2",
    "street_2": "Suite 200",
    "city": "Aurora",
    "state": "IL",
    "zip": "60505",
    "email": "www.democreditcounseling.example",
    "description": "Credit counseling course fee",
    "insurance": "Credit counseling course fee",
    "exchange": "Credit counseling course fee",
    "contents": "Credit counseling course fee",
    "relationship": "Friend",
    "payer": "Demo Friend",
    "nature": "Rideshare and delivery driving",
    "law": "Clean Water Act",
    "case_title": "Demo County v. Demo Filer",
    "case_number": "2026-CH-012345",
    "accountant": "Demo Bookkeeping",
    "ein": "12-3456789",
    "last_4": "1234",
    "date": "09/25/2026",
    "date_1": "09/25/2026",
    "date_2": "09/25/2026",
    "from": "09/25/2026",
    "to": "09/25/2026",
    "value": "12345.67",
    "value_1": "12345.67",
    "value_2": "12345.67",
    "amount_1": "12345.67",
    "amount_2": "12345.67",
    "balance": "12345.67",
    "checking": "yes",
    "other": "yes",
    "other_text": "Demo trust account",
    "still_have": "yes",
    "status": "on_appeal",
}
# Single words a sheet can't wrap, as wide as a filer ordinarily types: a common surname, a town
# of the district (its address line adds the comma), a family word within the relationship cap
# (Ruling T3-REL), and the widest amount D's widths took (9999999.99; 10000000.00 is wider than
# D's 58 pt column too). A column narrower than these refuses a row at Generate that the form's
# own boxes take.
WIDE_WORDS = {
    "payer": "Demo Hernandez",
    "city": "Carpentersville",
    "relationship": "Granddaughter",
    **dict.fromkeys(
        ("value", "value_1", "value_2", "amount_1", "amount_2", "balance"), "9999999.99"
    ),
}

# OC §7, copied: the only DigniFi words Form 107's sheets print (R-20, R-44).
APPROVED_SHEET_WORDS = {
    "AFFAIRS_SHEET_TITLE": "Official Form 107, Statement of Financial Affairs, line {n}",
    "AFFAIRS_SHEET_TITLE_L5_CURRENT": (
        "Official Form 107, Statement of Financial Affairs, line 5, current year"
    ),
    "AFFAIRS_SHEET_TITLE_L5_LAST": (
        "Official Form 107, Statement of Financial Affairs, line 5, last calendar year"
    ),
    "AFFAIRS_SHEET_TITLE_L5_PRIOR": (
        "Official Form 107, Statement of Financial Affairs, line 5, the calendar year before that"
    ),
    "AFFAIRS_L12_SHEET_COLUMN": "Statement for line 12",
    "AFFAIRS_SHEET_COLUMN_ADDRESS": "Address",
    "AFFAIRS_SHEET_COLUMN_CREDITOR": "Creditor's name and address",
    "AFFAIRS_SHEET_COLUMN_INSIDER": "Insider's name and address",
    "AFFAIRS_SHEET_COLUMN_COURT": "Court or agency's name and address",
}

# The page of the template each sheet's line is printed on.
SHEET_PAGES = {
    "f107_l2": 1,
    "f107_l5_current": 2,
    "f107_l5_last": 2,
    "f107_l5_prior": 2,
    "f107_l6": 3,
    "f107_l7": 4,
    "f107_l8": 4,
    "f107_l9": 5,
    "f107_l10": 5,
    "f107_l11": 6,
    "f107_l12": 6,
    "f107_l13": 6,
    "f107_l14": 7,
    "f107_l15": 7,
    "f107_l16": 7,
    "f107_l17": 8,
    "f107_l18": 8,
    "f107_l19": 9,
}


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="form107", password="pass")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    session = IntakeSession.objects.create(user=user, district=district)
    DebtorInfo.objects.create(
        session=session,
        first_name="Demo",
        middle_name="Q",
        last_name="Filer",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="demo@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(session=session)
    # No step 10 record: each test stores the answers it prints
    answer_household(session, financial_affairs=None)
    return session


def _tool():
    path = settings.BASE_DIR.parent / "data/forms/field_index/tools/build_form_107.py"
    spec = importlib.util.spec_from_file_location("build_form_107", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _drawn(session):
    """(the form's own widgets by full name, the parts document) of the session's drawn Form 107."""
    document = build_parts("form_107", session)
    pdf = PDFFormFiller().fill("form_107", document)
    shown = {}
    for widget in read_drawn("form_107", pdf, document["parts"]):
        if widget.copy is None:
            shown.setdefault(widget.full_name, []).append(widget)
    return shown, document


def _ticked(shown, name, page=None):
    """The states the boxes of a name tick, on one page or every page."""
    return sorted(
        w.state for w in shown[name] if w.state not in ("", "/Off") and page in (None, w.page)
    )


def _at(shown, name, tag):
    (widget,) = [w for w in shown[name] if w.tag == tag]
    return widget


def _text(shown, name):
    (widget,) = shown[name]
    return widget.value


def _sheets(document, group):
    return [p for p in document["parts"] if p["kind"] == "sheet" and p["group"] == group]


def _answer_rows(session, group, count, answer="yes", tail=()):
    """Store `count` copies of the group's row, then `tail`, under its line's answer, through the
    record that holds the line: lines 13-28 PropertyAffairsAnswers, the rest
    FinancialAffairsAnswers (R-3)."""
    key, rows, _, row, _ = GROUPS[group]
    stored = [dict(row) for _ in range(count)] + [dict(extra) for extra in tail]
    line = int(key[1:].split("_")[0])
    write = answer_property_affairs if line >= 13 else answer_financial_affairs
    write(session, **{key: answer, rows: stored})


def _ordinary(list_name, values=ORDINARY_CELLS):
    """A row of `values` (ORDINARY_CELLS unless given) filling every cell of a lines 13-28 list
    that has one."""
    row = {}
    for cell in PropertyAffairsAnswers.LIST_CELLS[list_name]:
        name = cell if cell in values else cell.partition("_")[2]
        if name in values:
            row[cell] = values[name]
    return row


def _caps():
    limits = settings.FORM_SCHEMAS_DIRECTORY / "form_107.limits.json"
    return json.loads(limits.read_text())["caps"]


def _at_cap(length):
    """Short words of narrow letters, exactly `length` long, ending on a letter: a value a sheet
    column wraps at its spaces."""
    text = ("abc " * length)[:length]
    return text[:-1] + "d" if text.endswith(" ") else text


def _capacity(group):
    """The group's slot capacity, read from the schema (R1-7), not from GROUPS."""
    return next(f.repeat_capacity for f in load_schema("form_107").fields if f.repeat == group)


@pytest.mark.slow
@pytest.mark.parametrize("group", list(GROUPS))
def test_a_blank_row_stored_past_the_boxes_makes_no_sheet(session, group):
    # DIG-560: an API client's all-blank row past the boxes is no row: no sheet of empty
    # numbered rows, and check29 says no page is attached (T3-R34).
    blank = {next(iter(GROUPS[group][3])): "   "}  # each GROUPS row's first cell is text
    _answer_rows(session, group, _capacity(group), tail=[blank])
    document = build_parts("form_107", session)
    PDFFormFiller().check("form_107", document)
    assert _sheets(document, group) == []
    assert document["parts"][0]["values"]["check29"] == "/no"


@pytest.mark.slow
def test_a_blank_statement_row_prints_no_sheet_row(session):
    answer_financial_affairs(
        session, l12_answer="yes", l12_statement=[{"text": "Demo words"}, {"text": "  "}]
    )
    (sheet,) = _sheets(build_parts("form_107", session), "f107_l12")
    assert [r["line"] for r in sheet["rows"]] == ["12.1"]


@pytest.mark.slow
def test_a_leading_blank_row_shifts_no_sheet_number(session):
    # R2-20: a blank row stored first shifts nothing: the one sheet row is the third real
    # row, numbered 7.3, and no real row is lost from the slots or the sheet.
    real = [dict(L7_ROW, name=f"Demo Insider {n}") for n in (1, 2, 3)]
    answer_financial_affairs(session, l7_answer="yes", l7_rows=[{"name": "   "}, *real])
    document = build_parts("form_107", session)
    PDFFormFiller().check("form_107", document)
    (sheet,) = _sheets(document, "f107_l7")
    assert [r["line"] for r in sheet["rows"]] == ["7.3"]
    assert any("Demo Insider 3" in cell for cell in sheet["rows"][0]["cells"])
    assert record_value(session, "affairs.l7_rows[].name") == [
        "Demo Insider 1",
        "Demo Insider 2",
        "Demo Insider 3",
    ]
    assert document["parts"][0]["values"]["check29"] == "/yes"
    answer_financial_affairs(
        session,
        l7_answer=None,
        l7_rows=None,
        l12_answer="yes",
        l12_statement=[{"text": "  "}, {"text": "First"}, {"text": "Second"}],
    )
    (statement,) = _sheets(build_parts("form_107", session), "f107_l12")
    assert [(r["line"], r["cells"]) for r in statement["rows"]] == [
        ("12.1", ["First"]),
        ("12.2", ["Second"]),
    ]


@pytest.mark.slow
@pytest.mark.parametrize(
    "answer,ticked",
    [
        ("not_married", ["/yes"]),
        ("married_spouse_filing", ["/married"]),
        ("married_together", ["/married"]),
        ("married_separately", ["/married"]),
        (None, []),
    ],
)
def test_line_1_prints_married_for_every_married_answer_and_nothing_unanswered(
    session, answer, ticked
):
    # Line 1 asks only Married or Not married: every married answer, separated included, is
    # Married (R-17), and a filer who hasn't answered gets neither box.
    answer_household(session, marital_status=answer)

    shown, _ = _drawn(session)

    assert _ticked(shown, "check1") == ticked


@pytest.mark.slow
@pytest.mark.parametrize(
    "lived,spouse,ticked",
    [
        ("no", None, {"T42": "/no"}),
        ("yes", "no", {"T42": "/no"}),
        ("yes", "yes", {"T43": "/yes"}),
        ("yes", None, {}),
        (None, None, {}),
        ("no", "yes", {"T42": "/no"}),
    ],
)
def test_line_3_follows_the_codebtors_answers(session, lived, spouse, ticked):
    # Line 3 asks whether the filer lived with a spouse in a community property state: Yes only
    # when Schedule H line 2's two answers are both Yes, No when either is No, else blank (R-16).
    answer_claims(session, community_lived=lived, community_spouse_lived_with=spouse)

    shown, _ = _drawn(session)

    assert {w.tag: w.state for w in shown["check3"] if w.page == 1 and w.state != "/Off"} == ticked


@pytest.mark.slow
def test_line_4_ticks_follow_the_typed_amounts_and_the_total_is_their_sum(session):
    answer_financial_affairs(session, l4_answer="yes", l4_current_wages="1200")
    shown, _ = _drawn(session)
    # The template's tick state for a ticked source is literally "no".
    assert _ticked(shown, "check4a Debtor 1") == ["/no"]
    assert _ticked(shown, "check4b Debtor 1") == []
    assert _text(shown, "Income 4a Debtor 1") == "1200.00"
    # Under the Yes, a period with nothing typed totals blank, never 0.00 for nothing given.
    assert _text(shown, "Income 4b Debtor 1") == ""
    assert _text(shown, "Income 4c Debtor 1") == ""

    # Under the Yes with no figure typed at all, every total prints blank and nothing ticks.
    answer_financial_affairs(session, l4_current_wages=None)
    shown, _ = _drawn(session)
    for box in ("check4a", "check4b", "check4c", "check4d", "check4e", "check4f"):
        assert _ticked(shown, f"{box} Debtor 1") == [], box
    for box in ("Income 4a Debtor 1", "Income 4b Debtor 1", "Income 4c Debtor 1"):
        assert _text(shown, box) == "", box

    # A typed $0 is an answer: it ticks its source and totals 0.00.
    answer_financial_affairs(session, l4_current_wages="0")
    shown, _ = _drawn(session)
    assert _ticked(shown, "check4a Debtor 1") == ["/no"]
    assert _text(shown, "Income 4a Debtor 1") == "0.00"

    # A figure that isn't one prints nowhere, and the total it would join prints blank.
    answer_financial_affairs(session, l4_current_wages="1200", l4_current_business="12.345")
    shown, _ = _drawn(session)
    assert _text(shown, "Income 4a Debtor 1") == ""
    assert _ticked(shown, "check4a Debtor 1") == ["/no"]
    assert _ticked(shown, "check4b Debtor 1") == []

    # Under No, nothing of the grid prints, whatever is stored.
    answer_financial_affairs(session, l4_answer="no", l4_last_wages="900", l4_prior_business="5")
    shown, _ = _drawn(session)
    for box in ("check4a", "check4b", "check4c", "check4d", "check4e", "check4f"):
        assert _ticked(shown, f"{box} Debtor 1") == [], box
    for box in ("Income 4a Debtor 1", "Income 4b Debtor 1", "Income 4c Debtor 1"):
        assert _text(shown, box) == "", box
    assert [w.value for w in shown["Year from 4b Debtor1"]] == ["", ""]
    assert [w.value for w in shown["Year from 4c Debtor1"]] == ["", ""]


def _years(shown):
    return {
        tag: _at(shown, name, tag).value
        for name, tag in (
            ("Year from 4b Debtor1", "T15"),
            ("Year from 4c Debtor1", "T22"),
            ("Year from 4b Debtor1", "T47"),
            ("Year from 4c Debtor1", "T56"),
        )
    }


@pytest.mark.slow
@pytest.mark.parametrize(
    "answers,years",
    [
        (
            {
                "l4_answer": "no",
                "l4_current_wages": "100",
                "l5_answer": "yes",
                "l5_current_rows": [{"source": "Demo rent", "amount": "50"}],
            },
            {"T15": "", "T22": "", "T47": "2025", "T56": "2024"},
        ),
        (
            {"l4_answer": "yes", "l4_current_wages": "100", "l5_answer": "no"},
            {"T15": "2025", "T22": "2024", "T47": "", "T56": ""},
        ),
        (
            {"l4_answer": "yes", "l5_answer": "yes"},
            {"T15": "", "T22": "", "T47": "", "T56": ""},
        ),
    ],
)
def test_each_year_box_prints_only_under_its_own_lines_yes(session, answers, years):
    # Each line's two year boxes print beside its own figures, under its own Yes (R-6): never
    # beside a grid the filer answered No to, and never with no figure to label. The pinned fill
    # date, 2026-10-16, stamps 2026 from any stored figure.
    answer_financial_affairs(session, **answers)

    shown, _ = _drawn(session)

    assert _years(shown) == years


@pytest.mark.slow
def test_the_year_boxes_print_the_stored_label_after_the_year_changes(session, monkeypatch):
    # Figures entered in 2026 are 2025's and 2024's whatever day the form is printed (R-4, S:781):
    # a later save of another answer after January 1 moves nothing.
    answer_financial_affairs(session, l4_answer="yes", l4_current_wages="100")
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2027, 1, 5))
    answer_financial_affairs(session, l2_answer="no")

    shown, _ = _drawn(session)

    assert _years(shown)["T15"] == "2025"
    assert _years(shown)["T22"] == "2024"


# Each line's Yes/No pair, with the key that answers it.
ANSWER_BOXES = {
    "check2": "l2_answer",
    "check4": "l4_answer",
    "check6b": "l6_answer",
    "check7": "l7_answer",
    "check8": "l8_answer",
    "check9": "l9_answer",
    "check10": "l10_answer",
    "check11": "l11_answer",
    "check12": "l12_answer",
}


@pytest.mark.slow
@pytest.mark.parametrize("value", [None, "no", "yes"])
@pytest.mark.parametrize("box", list(ANSWER_BOXES))
def test_every_line_answer_prints_neither_box_while_unanswered(session, box, value):
    # Never a No the filer didn't give (S:773). check6b is line 6's consumer-debts question, the
    # one this filer's Form 101 line 16 answer (consumer, answer_household's) shows.
    if value is not None:
        answer_financial_affairs(session, **{ANSWER_BOXES[box]: value})

    shown, _ = _drawn(session)

    assert _ticked(shown, box) == ([] if value is None else [f"/{value}"])


@pytest.mark.slow
@pytest.mark.parametrize(
    "value,check5,yes_box",
    [(None, [], []), ("no", ["/no"], []), ("yes", [], ["/yes"])],
)
def test_line_5s_two_boxes_print_neither_while_unanswered(session, value, check5, yes_box):
    # Line 5's No is check5 and its Yes is a second widget of check3, page 2's.
    if value is not None:
        answer_financial_affairs(session, l5_answer=value)

    shown, _ = _drawn(session)

    assert _ticked(shown, "check5") == check5
    assert _ticked(shown, "check3", page=2) == yes_box


@pytest.mark.slow
def test_line_6_prints_only_the_box_of_the_branch_it_was_given_under(session):
    # Line 6 asks about $600 for consumer debts and about $8,575 otherwise (R-5). An answer
    # given under one question never prints under the other: once Form 101 line 16 changes, the
    # answer and its rows print nowhere until the filer answers the question now shown.
    rows = [dict(L6_ROW, name=f"Demo Creditor {n}") for n in range(1, 5)]
    answer_financial_affairs(session, l6_answer="yes", l6_rows=rows)
    shown, document = _drawn(session)
    assert _ticked(shown, "check6b") == ["/yes"]
    assert _ticked(shown, "check6a") == []
    assert _sheets(document, "f107_l6")

    answer_petition(session, debt_nature="business")
    shown, document = _drawn(session)
    assert _ticked(shown, "check6a") == []
    assert _ticked(shown, "check6b") == []
    for n in (1, 2, 3):
        assert _text(shown, f"Creditors Name {n}") == ""
    assert _sheets(document, "f107_l6") == []

    answer_financial_affairs(session, l6_answer="yes")
    shown, _ = _drawn(session)
    assert _ticked(shown, "check6a") == ["/yes"]
    assert _ticked(shown, "check6b") == []


@pytest.mark.slow
def test_line_6s_other_words_print_only_beside_a_ticked_other(session):
    # The words beside Other say what the Other payment was for (R-8). Kept after Other is
    # unticked, they print nowhere, in a row's own box or on the sheet, as no answer a step's
    # choice hides ever prints (T4-OTHER).
    rows = [dict(L6_ROW, name=f"Demo Creditor {n}", other_text="Demo storage") for n in range(4)]
    answer_financial_affairs(session, l6_answer="yes", l6_rows=rows)
    shown, document = _drawn(session)
    (sheet,) = _sheets(document, "f107_l6")
    paid_for = [c["label"] for c in sheet["columns"]].index("Was this payment for…")
    assert _text(shown, "Other 1") == ""
    assert sheet["rows"][0]["cells"][paid_for] == "Car"

    answer_financial_affairs(session, l6_rows=[dict(row, other="yes") for row in rows])
    shown, document = _drawn(session)
    (sheet,) = _sheets(document, "f107_l6")
    assert _text(shown, "Other 1") == "Demo storage"
    assert sheet["rows"][0]["cells"][paid_for] == "Car, Other: Demo storage"


@pytest.mark.slow
def test_line_9s_status_prints_the_forms_own_state(session):
    # The status boxes' states come from the template, never spelt by hand (CODE-5): "on appeal"
    # is written with a space in the PDF and #20 in the index.
    words = {w.option_text: export_state(w.on_state) for w in load_index(TEMPLATE)["check9a"]}
    (status,) = [f for f in load_schema("form_107").fields if f.pdf_field == "check9a"]
    assert status.choices == {
        "pending": words["Pending"],
        "on_appeal": words["On appeal"],
        "concluded": words["Concluded"],
    }
    assert status.choices["on_appeal"] == "/on appeal"
    assert option_text(TEMPLATE, "check9a", "/on appeal") == "On appeal"

    answer_financial_affairs(session, l9_answer="yes", l9_rows=[dict(L9_ROW, status="on_appeal")])
    shown, _ = _drawn(session)

    assert _ticked(shown, "check9a") == ["/on appeal"]


def _page_words(number):
    with fitz.open(settings.PDF_FORMS_DIRECTORY / TEMPLATE) as doc:
        return " ".join(doc[number - 1].get_text().split())


def _whole_word(label: str, text: str) -> bool:
    """Whether the text holds the label whole, case and all: no letter or digit on either side,
    an underscore counting as a boundary (page 5 prints "Case title____")."""
    pattern = r"(?<![^\W_])" + re.escape(label) + r"(?![^\W_])"
    return re.search(pattern, " ".join(text.split())) is not None


def test_the_column_word_match_is_whole_word():
    # "To" is in "Total" and "Date" in "Dates" on nearly every page: only a whole-word match
    # shows a column's words are the form's own (DIG-562 #7, Ruling 4gii-19).
    assert _whole_word("To", "From To")
    assert _whole_word("Case title", "Case title____")
    assert not _whole_word("To", "Total")
    assert not _whole_word("Date", "Dates")
    assert not _whole_word("Value", "Values")


def test_every_sheet_column_word_is_the_forms_own_or_approved():
    # A sheet prints only the form's own column words or the owner's approved ones (R-44):
    # each other label is found whole-word on the page its line is printed on.
    groups = {
        name: group
        for name, group in load_schema("form_107").groups.items()
        if group.sheet is not None
    }
    assert sorted(groups) == sorted(SHEET_PAGES)
    approved = set(APPROVED_SHEET_WORDS.values())
    for name, group in groups.items():
        page = _page_words(SHEET_PAGES[name])
        for column in group.sheet.columns:
            assert column.label in approved or _whole_word(column.label, page), (name, column.label)


def test_the_printed_sheet_words_are_the_approved_ones():
    tool = _tool()
    assert {name: getattr(tool, name) for name in APPROVED_SHEET_WORDS} == APPROVED_SHEET_WORDS
    titles = {name: group.sheet.title for name, group in load_schema("form_107").groups.items()}
    line_title = APPROVED_SHEET_WORDS["AFFAIRS_SHEET_TITLE"]
    assert titles == {
        **{
            f"f107_l{n}": line_title.format(n=n)
            for n in (2, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19)
        },
        "f107_l5_current": APPROVED_SHEET_WORDS["AFFAIRS_SHEET_TITLE_L5_CURRENT"],
        "f107_l5_last": APPROVED_SHEET_WORDS["AFFAIRS_SHEET_TITLE_L5_LAST"],
        "f107_l5_prior": APPROVED_SHEET_WORDS["AFFAIRS_SHEET_TITLE_L5_PRIOR"],
    }


@pytest.mark.parametrize("group", list(GROUPS))
def test_a_row_past_capacity_goes_on_the_lines_own_sheet_numbered_by_the_line(session, group):
    # Nothing the filer lists is dropped (S:785): the row past the form's boxes prints on the
    # line's own sheet, numbered by the line, under that sheet's own title.
    _, _, capacity, _, first_line = GROUPS[group]
    _answer_rows(session, group, capacity + 1)

    document = build_parts("form_107", session)
    PDFFormFiller().check("form_107", document)

    (sheet,) = _sheets(document, group)
    assert sheet["rows"][0]["line"] == first_line
    assert len(sheet["rows"]) == 1
    assert sheet["title"] == load_schema("form_107").groups[group].sheet.title
    # The form says the sheet is attached (S:785).
    assert document["parts"][0]["values"]["check29"] == "/yes"


def test_a_third_lawsuits_case_number_prints_whole_on_line_9s_sheet(session):
    # A court's case number has no space to wrap at, and a sheet never shrinks its text: line 9's
    # column takes an ordinary one whole, as rows 1 and 2's boxes do, so a third lawsuit is never
    # refused at Generate for the number the court gave it (FR-L9-WIDTH).
    number = "2024-CH-0012345"
    answer_financial_affairs(
        session, l9_answer="yes", l9_rows=[dict(L9_ROW, case_number=number) for _ in range(3)]
    )

    document = build_parts("form_107", session)
    PDFFormFiller().check("form_107", document)

    (sheet,) = _sheets(document, "f107_l9")
    column = [c["label"] for c in sheet["columns"]].index("Case number")
    assert sheet["rows"][0]["cells"][column] == number


def test_line_12s_statement_prints_on_its_own_sheet_only_under_yes(session):
    answer_financial_affairs(
        session, l12_answer="yes", l12_statement=[{"text": "A Demo receiver held my car."}]
    )
    document = build_parts("form_107", session)
    (sheet,) = _sheets(document, "f107_l12")
    assert [row["line"] for row in sheet["rows"]] == ["12.1"]
    assert sheet["rows"][0]["cells"] == ["A Demo receiver held my car."]

    answer_financial_affairs(session, l12_answer="no")
    assert _sheets(build_parts("form_107", session), "f107_l12") == []


@pytest.mark.slow
def test_rows_under_a_no_print_nothing_on_the_page_or_any_sheet(session):
    # Rows kept behind a No are the filer's to delete or show again, never to print (S:780).
    for group, (_, _, capacity, _, _) in GROUPS.items():
        _answer_rows(session, group, capacity + 1, answer="no")
    answer_financial_affairs(session, l12_answer="no", l12_statement=[{"text": "Demo words"}])

    shown, document = _drawn(session)

    assert [p for p in document["parts"] if p["kind"] == "sheet"] == []
    fields = load_schema("form_107").fields
    for group in GROUPS:
        slots = [f for f in fields if f.repeat == group]
        assert slots, group
        for f in slots:
            for w in shown[f.pdf_field]:
                if f.tag is None or (w.page, w.tag) == (f.page, f.tag):
                    assert (w.value, w.state in ("", "/Off")) == ("", True), (group, f.pdf_field)


def _check29(shown):
    """What the drawn page 12 ticks for "Did you attach additional pages…?"."""
    return _ticked(shown, "check29", page=12)


@pytest.mark.slow
def test_check29_ticks_yes_only_when_a_sheet_is_attached(session):
    # The form asks whether pages are attached (P6, R-34): Yes exactly when a row past the form's
    # boxes, or line 12's statement, prints on an attached sheet, so the court looks for it.
    shown, _ = _drawn(session)
    assert _check29(shown) == ["/no"]

    _answer_rows(session, "f107_l7", 3)
    shown, document = _drawn(session)
    assert _sheets(document, "f107_l7")
    assert _check29(shown) == ["/yes"]

    answer_financial_affairs(
        session,
        l7_answer=None,
        l7_rows=None,
        l12_answer="yes",
        l12_statement=[{"text": "A Demo receiver held my car."}],
    )
    shown, document = _drawn(session)
    assert [p["group"] for p in document["parts"] if p["kind"] == "sheet"] == ["f107_l12"]
    assert _check29(shown) == ["/yes"]


@pytest.mark.slow
def test_check29_keeps_what_was_filed(session):
    # A filed statement prints what was filed (R-34, DIG-155): its stored No stays No, though the
    # filer has since listed more rows than the form's boxes hold.
    filed = build_parts("form_107", session)
    assert filed["parts"][0]["values"]["check29"] == "/no"
    form = GeneratedForm.objects.create(
        session=session,
        form_type="form_107",
        status="filed",
        generated_by=session.user,
        field_values=json.dumps(filed),
    )
    _answer_rows(session, "f107_l7", 3)
    assert build_parts("form_107", session)["parts"][0]["values"]["check29"] == "/yes"
    client = APIClient()
    client.force_authenticate(user=session.user)

    response = client.get(reverse("generated-forms-download", kwargs={"pk": form.pk}))

    assert response.status_code == 200
    drawn = read_drawn("form_107", response.content, filed["parts"])
    ticked = [w.state for w in drawn if w.full_name == "check29" and w.state not in ("", "/Off")]
    assert ticked == ["/no"]


def test_rows_that_print_nothing_never_tick_check29(session):
    # Rows kept behind a No, or under a line 6 question the filer no longer sees, go on no sheet,
    # so they never tick Yes to attached pages (COV-21, Review Focus 2).
    _answer_rows(session, "f107_l7", 3, answer="no")
    document = build_parts("form_107", session)
    assert _sheets(document, "f107_l7") == []
    assert document["parts"][0]["values"]["check29"] == "/no"

    _answer_rows(session, "f107_l6", 4)
    assert build_parts("form_107", session)["parts"][0]["values"]["check29"] == "/yes"
    answer_petition(session, debt_nature="business")  # line 6's other question now shows
    document = build_parts("form_107", session)
    assert [p for p in document["parts"] if p["kind"] == "sheet"] == []
    assert document["parts"][0]["values"]["check29"] == "/no"


def test_every_affairs_amount_on_a_sheet_prints_to_the_cent(session):
    rows = [dict(L6_ROW) for _ in range(3)]
    rows += [dict(L6_ROW, paid="1250.5"), dict(L6_ROW, paid="12.345")]
    answer_financial_affairs(session, l6_answer="yes", l6_rows=rows)

    document = build_parts("form_107", session)
    PDFFormFiller().check("form_107", document)

    (sheet,) = _sheets(document, "f107_l6")
    paid = [c["label"] for c in sheet["columns"]].index("Total amount paid")
    assert [row["cells"][paid] for row in sheet["rows"]] == ["1250.50", ""]


def test_the_debtor_2_and_same_as_debtor_1_boxes_stay_unbound():
    # A single filer's statement (P10, R-36): nothing prints in a spouse's box, and no "Same as
    # Debtor 1" box is ticked for them.
    index = json.loads((settings.FORM_INDEX_DIRECTORY / "b_107_0425-form.index.json").read_text())
    spouse = [r for r in index if "Debtor 2" in r["full_name"] or "Debtor2" in r["full_name"]]
    assert len(spouse) == 44
    lines_1_to_12 = [r for r in spouse if r["line"].isdigit() and int(r["line"]) <= 12]
    assert len(lines_1_to_12) == 41
    assert sorted(r["full_name"] for r in spouse if r not in lines_1_to_12) == [
        "Date signed Debtor 2",
        "Debtor 2",
        "Signature of Debtor 2",
    ]
    same = {r["full_name"] for r in index if r["option_text"] == "Same as Debtor 1"}
    assert same == {"check1b", "check1b2", "check1c", "check1c2"}

    bound = {f.pdf_field for f in load_schema("form_107").fields}
    unbound = {r["full_name"] for r in spouse} | same | {"Case number", "Check if this is an"}
    assert bound & unbound == set()


def test_page_12_keeps_its_signature_lines_and_the_paid_help_pair():
    # Page 12's four boxes stay as they were, written by the tool's PAGE_12_KEPT (R-2, R2-12).
    tool = _tool()
    schema = json.loads((settings.FORM_SCHEMAS_DIRECTORY / "form_107.json").read_text())
    by_name = {f["pdf_field"]: f for f in schema["fields"]}
    assert by_name["check30"]["binding"] == "answer:form_101.paid_non_attorney_preparer"
    assert by_name["Name of person agreed to pay"]["binding"] == "answer:form_101.preparer_name"
    for name in ("Signature of Debtor 1", "Date signed Debtor 1"):
        assert by_name[name]["binding"] is None
        assert by_name[name]["source"] == "signature"
    assert [f for f in schema["fields"] if f in tool.PAGE_12_KEPT] == tool.PAGE_12_KEPT
    cropped = {crop.widget["full_name"] for crop in tool._crops(tool._index())}
    assert {f["pdf_field"] for f in tool.PAGE_12_KEPT} & cropped == set()
    assert [f for f in schema["fields"] if str(f["binding"]).startswith("answer:form_107.")] == []


def _blank(value) -> bool:
    return value in (None, "", "/Off")


@pytest.mark.parametrize(
    "values", [ORDINARY_CELLS, {**ORDINARY_CELLS, **WIDE_WORDS}], ids=["ordinary", "wide_words"]
)
@pytest.mark.parametrize("group", PART_2_GROUPS)
def test_each_sheet_prints_an_ordinary_row_whole(session, group, values):
    # A third gift, payment or transfer is what filers ordinarily type, and a sheet never shrinks
    # its text: each column takes an ordinary value whole, so Generate never refuses a row past
    # the form's boxes for a website, a date or an amount (R-35, FR-L9-WIDTH, Ruling 4gii-20),
    # nor for a surname, a town or an amount whose one word is wide (WIDE_WORDS).
    key, list_name, capacity, _, _ = GROUPS[group]
    row = _ordinary(list_name, values)
    caps = _caps()
    for cell, value in row.items():
        cap = caps.get(f"{list_name}.{cell}")
        assert cap is None or len(value) <= cap, (cell, value, cap)
    stored = [dict(row) for _ in range(capacity + 1)]
    answer_property_affairs(session, **{key: "yes", list_name: stored})

    (sheet,) = _sheets(build_parts("form_107", session), group)

    assert len(sheet["rows"]) == 1
    assert all(cell.strip() for cell in sheet["rows"][0]["cells"]), sheet["rows"][0]
    plan_sheet("form_107", sheet_spec(sheet), sheet)


@pytest.mark.parametrize(
    "group", ["f107_l13", "f107_l14", "f107_l16", "f107_l17", "f107_l18", "f107_l19"]
)
def test_a_covered_row_at_every_cap_fits_its_sheet(session, group):
    # A column that composes several cells (a name and address, a trust's name split over two
    # boxes) holds each at its cap, together: the caps keep the row on one page, so Generate never
    # refuses a row every box of which the step let through (R-30, R1-11).
    key, list_name, capacity, row, _ = GROUPS[group]
    caps = _caps()
    stored_cells = PropertyAffairsAnswers.LIST_CELLS[list_name]
    at_cap = dict(row)
    capped = []
    for column in load_schema("form_107").groups[group].sheet.columns:
        if not column.covers:
            continue
        printed = [column.binding, *column.covers]
        for cell in (b.rsplit(".", 1)[1] for b in printed):
            if cell not in stored_cells:
                continue
            cap = caps.get(f"{list_name}.{cell}")
            at_cap[cell] = ORDINARY_CELLS[cell] if cap is None else _at_cap(cap)
            if cap is not None:
                capped.append(cell)
                assert len(at_cap[cell]) == cap, (cell, cap)
    assert capped
    stored = [dict(row) for _ in range(capacity)] + [at_cap]
    answer_property_affairs(session, **{key: "yes", list_name: stored})

    document = build_parts("form_107", session)

    (sheet,) = _sheets(document, group)
    assert len(sheet["rows"]) == 1
    PDFFormFiller().check("form_107", document)


@pytest.mark.parametrize("group", PART_2_GROUPS)
def test_check29_follows_each_part_2_group(session, group):
    # The form asks whether pages are attached (P6, R-34): No while every row fits the line's
    # boxes, Yes once a row goes on its sheet, and No for an all-blank row stored past the boxes,
    # which is no row (DIG-560).
    capacity = _capacity(group)
    _answer_rows(session, group, capacity)
    document = build_parts("form_107", session)
    assert _sheets(document, group) == []
    assert document["parts"][0]["values"]["check29"] == "/no"

    _answer_rows(session, group, capacity + 1)
    document = build_parts("form_107", session)
    assert len(_sheets(document, group)) == 1
    assert document["parts"][0]["values"]["check29"] == "/yes"

    blank = {next(iter(GROUPS[group][3])): "   "}
    _answer_rows(session, group, capacity, tail=[blank])
    document = build_parts("form_107", session)
    assert _sheets(document, group) == []
    assert document["parts"][0]["values"]["check29"] == "/no"


@pytest.mark.parametrize("group", PART_2_GROUPS)
def test_a_yes_prints_only_its_own_lines_boxes(session, group):
    # Sixteen groups of near-identical boxes (R2-3): a box wired to another line's Yes would print
    # a gift or a transfer in a line the filer never answered.
    key, _, _, row, _ = GROUPS[group]
    line = int(key[1:].split("_")[0])
    _answer_rows(session, group, 1)

    document = build_parts("form_107", session)

    values = document["parts"][0]["values"]
    fields = load_schema("form_107").fields
    others = [
        f
        for f in fields
        if (gate := re.fullmatch(r"affairs_l(\d+)_rows", f.conditional_on or ""))
        and int(gate[1]) != line
    ]
    assert others
    assert [_key(f) for f in others if not _blank(values.get(_key(f)))] == []
    cells = {*row, *(half for cell in row for half in SPLIT_CELLS.get(cell, ()))}
    own = [
        f
        for f in fields
        if f.repeat == group and f.row == 1 and f.binding.rsplit(".", 1)[1] in cells
    ]
    assert own
    assert [_key(f) for f in own if _blank(values.get(_key(f)))] == []
    assert [p for p in document["parts"] if p["kind"] == "sheet"] == []


@pytest.mark.slow
def test_rows_under_an_unanswered_line_print_nothing(session):
    # Rows an API client stored with no answer print nowhere: the filer has said neither Yes nor
    # No, so nothing they listed is sworn to yet (S:773, R2-3).
    for group, (_, _, capacity, _, _) in GROUPS.items():
        _answer_rows(session, group, capacity + 1, answer=None)
    answer_financial_affairs(session, l12_statement=[{"text": "Demo words"}])

    shown, document = _drawn(session)

    assert [p for p in document["parts"] if p["kind"] == "sheet"] == []
    fields = load_schema("form_107").fields
    for group in GROUPS:
        slots = [f for f in fields if f.repeat == group]
        assert slots, group
        for f in slots:
            for w in shown[f.pdf_field]:
                if f.tag is None or (w.page, w.tag) == (f.page, f.tag):
                    assert (w.value, w.state in ("", "/Off")) == ("", True), (group, f.pdf_field)
    assert _check29(shown) == ["/no"]


# (list, row, street box, second street box, city box, state box, ZIP box), typed from the
# placement table, never read from the schema: the upper street box takes the street on every line
# (R-18, R-20), though lines 13 and 14 caption only the lower one "Number Street", and the state
# takes the box between the city's and the ZIP's, though line 14 prints its captions to their left
# (Ruling T3-MIN).
ADDRESS_BLOCKS = [
    ("l13_rows", 1, "address 13a", "Address2 13a", "City 13a", "State 13a", "ZIP Code 13a"),
    ("l13_rows", 2, "address 13b", "Address2 13b", "City 13b", "State 13b", "ZIP Code 13b"),
    ("l14_rows", 1, "address 14", "Address2 14", "City 14", "State 14", "ZIP Code 14"),
    ("l16_rows", 1, "address 16a", "Address2 16a", "City 16a", "State 16a", "ZIP Code 16a"),
    ("l16_rows", 2, "address 16b", "Address2 16b", "City 16b", "State 16b", "ZIP Code 16b"),
    ("l17_rows", 1, "address 17", "Address2 17", "City 17", "State 17", "ZIP Code 17"),
    ("l18_rows", 1, "address 18a", "Address2 18a", "City 18a", "State 18a", "ZIP Code 18a"),
    ("l18_rows", 2, "address 18b", "Address2 18b", "City 18b", "State 18b", "ZIP Code 18b"),
]


@pytest.mark.slow
@pytest.mark.parametrize("list_name", ["l13_rows", "l14_rows", "l16_rows", "l17_rows", "l18_rows"])
def test_each_address_block_reads_top_to_bottom(session, list_name):
    # An address read bottom to top, or a second row's city in the first row's box, sends the
    # court's notice nowhere: each box prints its own row's own part.
    blocks = [block for block in ADDRESS_BLOCKS if block[0] == list_name]
    key, _, _, row, _ = GROUPS[f"f107_{list_name.removesuffix('_rows')}"]
    rows = [
        dict(
            row,
            street=f"1 Upper St {letter}",
            street_2=f"Lower Unit {letter}",
            city=f"Demo City {letter}",
            state=state,
            zip=f"6060{n}",
        )
        for (_, n, *_), letter, state in zip(blocks, "ab", ("IL", "WI"), strict=False)
    ]
    answer_property_affairs(session, **{key: "yes", list_name: rows})

    shown, _ = _drawn(session)

    for (_, _, *boxes), stored in zip(blocks, rows, strict=True):
        printed = [_text(shown, box) for box in boxes]
        parts = ("street", "street_2", "city", "state", "zip")
        assert printed == [stored[c] for c in parts], boxes
