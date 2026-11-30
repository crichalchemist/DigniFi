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
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.models import DebtorInfo, IncomeInfo, IntakeSession
from apps.intake.tests.builders import (
    answer_claims,
    answer_financial_affairs,
    answer_household,
    answer_petition,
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
    key, rows, _, row, _ = GROUPS[group]
    stored = [dict(row) for _ in range(count)] + [dict(extra) for extra in tail]
    answer_financial_affairs(session, **{key: answer, rows: stored})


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


def test_every_sheet_column_word_is_the_forms_own_or_approved():
    # A sheet prints only the form's own column words or the owner's approved ones (R-44):
    # each other label is found on the page its line is printed on.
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
            assert column.label in approved or column.label in page, (name, column.label)


def test_the_printed_sheet_words_are_the_approved_ones():
    tool = _tool()
    assert {name: getattr(tool, name) for name in APPROVED_SHEET_WORDS} == APPROVED_SHEET_WORDS
    titles = {name: group.sheet.title for name, group in load_schema("form_107").groups.items()}
    line_title = APPROVED_SHEET_WORDS["AFFAIRS_SHEET_TITLE"]
    assert titles == {
        **{f"f107_l{n}": line_title.format(n=n) for n in (2, 6, 7, 8, 9, 10, 11, 12)},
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


def test_lines_13_to_28_are_carried_as_they_were():
    # Lines 13 to 28 and page 12 wait for step 11 (4g): until then they print exactly what they
    # did at 228371f, from the frozen sidecar (R-18), and tier 2 still asserts the same cases.
    from apps.forms.tests import test_oracle_tier2

    carried_path = settings.BASE_DIR.parent / "data/forms/field_index/tools/form_107_carried.json"
    carried = json.loads(carried_path.read_text())
    schema = json.loads((settings.FORM_SCHEMAS_DIRECTORY / "form_107.json").read_text())
    names = {f["pdf_field"] for f in carried}
    assert len(names) == len(carried) == 238
    assert [f for f in schema["fields"] if f["pdf_field"] in names] == carried

    lines = {}
    for row in json.loads(
        (settings.FORM_INDEX_DIRECTORY / "b_107_0425-form.index.json").read_text()
    ):
        lines.setdefault(row["full_name"], set()).add(row["line"])

    def on_lines_13_to_28(name):
        # A tier 2 case names its box's full name: check3, the year boxes and line 7's row b ZIP
        # are each drawn on two of lines 1-12, so a box counts only when all its lines do.
        return all(line.isdigit() and 13 <= int(line) <= 28 for line in lines[name])

    later = [
        p
        for p in test_oracle_tier2.CASES
        if p.values[0] == "form_107" and on_lines_13_to_28(p.values[1])
    ]
    assert len(later) == 96
