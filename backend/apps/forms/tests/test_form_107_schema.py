"""
What the Statement of Financial Affairs (Form 107) prints from the intake (step 2 spec
§6.4, Appendix A.11; forms step 4f-ii).

Business intent: the filer's name heads every page, so a page separated from the filing
still says whose it is. Each of lines 1-12's row boxes prints the cell the form asks for
there, in the row it sits on, so a creditor's payment never lands beside another's name.
An old SOFA report, whose tables stay until 4i, and an answer the old questions pages
stored for lines 1-12, change nothing the form prints.
"""

import json
import re
from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.forms.registry import build_field_values
from apps.forms.schema import load_schema
from apps.forms.services.affairs_fit import _PRINTED_AS
from apps.forms.services.answer_records import PAID_FOR_WORDS, WHAT_HAPPENED_WORDS
from apps.forms.services.derivations import DERIVATIONS, PREDICATES
from apps.forms.services.fill_resolver import resolve
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.models import (
    DebtorInfo,
    FormAnswer,
    IntakeSession,
    SOFACreditorPayment,
    SOFAPriorIncome,
    SOFAReport,
)
from apps.intake.tests.builders import answer_petition

User = get_user_model()


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="schema107", password="pass")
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
        first_name="Jane",
        middle_name="Q",
        last_name="Doe",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    return session


def _fill(session):
    return PDFFormFiller().fill("form_107", resolve(load_schema("form_107"), session))


@pytest.mark.slow
def test_the_filers_name_heads_every_page(session):
    printed = read_drawn("form_107", _fill(session))

    # Each page's header widget is drawn on its own page.
    pages = [w.page for w in printed if w.full_name == "Debtor 1" and w.value == "Jane Q Doe"]
    assert pages == list(range(1, 13))
    # A single filer's statement: the spouse's line stays blank.
    assert [w.value for w in printed if w.full_name == "Debtor 2"] == [""]


def test_an_old_sofa_report_alone_changes_nothing_form_107_prints(session):
    # "Alone": this session has no stored answer:form_107 FormAnswer. Since 4f-ii's T-ii.2 the 28
    # boxes the old report's two Yes answers once gated print the filer's step 10 answers, and no
    # binding or predicate reads the report, so nothing old prints; the next test adds the old
    # answers too (ledger H6, rulings FR-SOFA-TEST and T2-SOFA).
    before = build_field_values("form_107", session)
    report = SOFAReport.objects.create(
        session=session, has_prior_income=True, has_creditor_payments=True, has_business=True
    )
    SOFAPriorIncome.objects.create(
        report=report, year=2025, source="Demo wages", gross_amount=Decimal("1000.00")
    )
    SOFACreditorPayment.objects.create(
        report=report, creditor_name="Demo Bank", total_paid=Decimal("700.00")
    )
    assert build_field_values("form_107", IntakeSession.objects.get(pk=session.pk)) == before


def test_an_old_form_107_answer_and_an_old_report_change_nothing_form_107_prints(session):
    # An answer the old questions pages stored for a box 228371f gated on the old report's
    # prior-income Yes (check4a Debtor 1) and one for a box it gated on the creditor-payments Yes
    # (Other 1): with both rows and a report saying Yes, Form 107 prints only the filer's line 4
    # and line 6 answers, never these (ledger H6, ruling T2-SOFA).
    before = build_field_values("form_107", session)
    SOFAReport.objects.create(session=session, has_prior_income=True, has_creditor_payments=True)
    FormAnswer.objects.create(
        session=session, form_type="form_107", field_key="check4a Debtor 1", value="yes"
    )
    FormAnswer.objects.create(
        session=session, form_type="form_107", field_key="Other 1", value="Demo other"
    )
    assert build_field_values("form_107", IntakeSession.objects.get(pk=session.pk)) == before


# Line 6 asks Form 101 line 16a again, one box an answer (4d-R7): the filer's own line 16 answer
# ticks exactly one of its two boxes, and an unanswered line 16 ticks neither.
LINE_6_TICKED = {
    "consumer": {"T6": "/yes"},
    "business": {"T3": "/no"},
    "neither": {"T3": "/no"},
    None: {},
}


@pytest.mark.slow
@pytest.mark.parametrize("answer", LINE_6_TICKED)
def test_each_debt_nature_answer_ticks_exactly_one_line_6_box(session, answer):
    answer_petition(session, debt_nature=answer)
    if answer is None:
        assert "debt_nature" not in session.petition_answers.get_answers()
    line_6 = [w for w in read_drawn("form_107", _fill(session)) if w.full_name == "check6"]
    assert sorted(w.tag for w in line_6) == ["T3", "T6"]
    ticked = {w.tag: w.state for w in line_6 if w.state not in ("", "/Off")}
    assert ticked == LINE_6_TICKED[answer]


def test_line_6s_two_debt_nature_boxes_are_kept_as_4d_built_them():
    # The pair 4d tagged stays two bindings of one name, one widget each (R-D6, 4d-R7).
    pair = {f.tag: f for f in load_schema("form_107").fields if f.pdf_field == "check6"}
    assert {tag: (f.page, f.rule, f.choices, f.legal_review) for tag, f in pair.items()} == {
        "T6": (3, "debt_nature_consumer", {"true": "/yes"}, True),
        "T3": (3, "debt_nature_not_consumer", {"true": "/no"}, False),
    }


RETIRED_FORM_ANSWER_PREDICATES = (
    "has_legal_actions",
    "has_financial_accounts",
    "has_property_loss",
    "has_property_transfers",
    "has_closed_accounts",
    "has_safe_deposit",
    "has_environmental",
    "has_accountant",
    "has_insider_payments",
    "has_prior_bankruptcy",
    "has_joint_filer",
    "has_address_history",
)


def test_nothing_registers_the_ask_pages_predicates_or_rule():
    # R-29: nothing reads these FormAnswer gates any more. P8 deleted the last four, with the
    # joint_filer_check rule, in 4i-ii, so no schema may name any of the 13 and the registries
    # hold none.
    assert [name for name in RETIRED_FORM_ANSWER_PREDICATES if name in PREDICATES] == []
    assert "joint_filer_check" not in DERIVATIONS
    retired = (*RETIRED_FORM_ANSWER_PREDICATES, "joint_filer_check")
    named = {
        path.name: [name for name in retired if name in path.read_text()]
        for path in settings.FORM_SCHEMAS_DIRECTORY.glob("*.json")
    }
    assert {name: found for name, found in named.items() if found} == {}


def _index_rows():
    path = settings.FORM_INDEX_DIRECTORY / "b_107_0425-form.index.json"
    return json.loads(path.read_text())


def test_the_filers_name_is_bound_once_for_every_page():
    # One untagged binding fills the header's name on each of the twelve pages.
    (name,) = [f for f in load_schema("form_107").fields if f.pdf_field == "Debtor 1"]
    assert (name.tag, name.rule) == (None, "full_name")
    pages = sorted(r["page"] for r in _index_rows() if r["full_name"] == "Debtor 1")
    assert pages == list(range(1, 13))


def _starts(words):
    return lambda row: row["label"].startswith(words)


def _street(row):
    return row["label"].startswith("Number Street") and "2nd line" not in row["label"]


def _ticks(words):
    return lambda row: row["option_text"] == words


# Each row cell → the index row of the box it fills: its label (a text box) or the words the form
# prints beside it (a box). Keyed "<list>.<cell>" where two lists' cells of one name differ.
CELL_ROWS = {
    "name": lambda row: "Name" in row["label"],
    "street": _street,
    "street_2": lambda row: "2nd line" in row["label"],
    "city": _starts("City"),
    "state": _starts("State"),
    "zip": _starts("ZIP Code"),
    "from": lambda row: row["label"] == "From",
    "to": lambda row: row["label"] == "To",
    "date_1": _starts("Dates of payment"),
    "date_2": _starts("Dates of payment"),
    "date_3": _starts("Dates of payment"),
    "paid": _starts("Total amount paid"),
    "owed": _starts("Amount you still owe"),
    "other_words": _starts("Other"),
    "reason": _starts("Reason for this payment"),
    "source": lambda row: "Sources of income - describe" in row["label"],
    "case_title_1": lambda row: row["label"] == "Case title",
    "case_title_2": _starts("Case title (2nd line)"),
    "case_number": lambda row: row["label"] == "Case number",
    "nature": lambda row: row["label"] == "Nature of the case",
    "court_name": lambda row: row["label"] == "Court Name",
    "court_street": _street,
    "court_city": _starts("City"),
    "court_state": _starts("State"),
    "court_zip": _starts("ZIP Code"),
    "status": lambda row: row["option_text"] in ("Pending", "On appeal", "Concluded"),
    "property": _starts("Describe the property"),
    "value": _starts("Value of the property"),
    "action": _starts("Describe the action the creditor took"),
    "last_4": _starts("Last 4 digits of account number"),
    "l5_current_rows.amount": lambda row: "Gross income from each source" in row["label"],
    "l5_last_rows.amount": lambda row: "Gross income from each source" in row["label"],
    "l5_prior_rows.amount": lambda row: "Gross income from each source" in row["label"],
    "l10_rows.date": lambda row: row["label"] == "Date",
    "l11_rows.date": lambda row: row["label"] == "Date action was taken",
    "l11_rows.amount": lambda row: row["label"] == "Amount",
    **{cell: _ticks(words) for cell, words in {**PAID_FOR_WORDS, **WHAT_HAPPENED_WORDS}.items()},
}
SLOT = re.compile(r"affairs\.(l(\d+)_\w+)\[\]\.(\w+)")


def test_each_row_box_prints_the_cell_its_index_row_names_on_its_own_line_and_row():
    # The boxes were placed from the index, which read each one off the page; a binding on the
    # wrong box would print a payment's date as its amount, or line 8's insider on line 7. Lines
    # 13-28's index labels are not reliable enough to judge by (Ruling 4gii-18: Email 16a's says
    # "Persons relationship to you"), so their boxes are judged by the tool's crops and tier 1.
    rows = _index_rows()
    slots = [
        f
        for f in load_schema("form_107").fields
        if f.repeat and f.repeat.startswith("f107") and int(SLOT.fullmatch(f.binding)[2]) <= 12
    ]
    # Lines 2 and 5-11's 190 row boxes: lines 1-12's 218 bindings less each line's answer boxes,
    # line 3's pair, line 4's grid and line 5's year boxes (28).
    assert len(slots) == 190
    wrong = []
    tops = {}
    for f in slots:
        list_name, line, cell = SLOT.fullmatch(f.binding).groups()
        widgets = [
            r
            for r in rows
            if r["full_name"] == f.pdf_field
            and (f.tag is None or (r["page"], r["tag"]) == (f.page, f.tag))
        ]
        check = CELL_ROWS.get(f"{list_name}.{cell}") or CELL_ROWS[cell]
        if not widgets or not all(check(r) and r["line"] == line for r in widgets):
            wrong.append((f.repeat, f.row, f.pdf_field, cell))
        tops.setdefault((f.repeat, cell), []).append((f.row, min(r["rect"][1] for r in widgets)))
    assert wrong == []
    # Row n + 1 sits below row n in every column, so each row's boxes are one row's.
    for (group, cell), placed in tops.items():
        placed.sort()
        assert [top for _, top in placed] == sorted(top for _, top in placed), (group, cell)
        assert [row for row, _ in placed] == list(range(1, len(placed) + 1)), (group, cell)
    # A row's three payment dates go down its column in order.
    dates = {}
    for f in slots:
        cell = f.binding.rsplit(".", 1)[1]
        if cell in ("date_1", "date_2", "date_3"):
            (top,) = {r["rect"][1] for r in rows if r["full_name"] == f.pdf_field}
            dates.setdefault((f.repeat, f.row), {})[cell] = top
    for key, top in dates.items():
        assert top["date_1"] < top["date_2"] < top["date_3"], key


def test_every_labelled_cell_has_a_slot_or_a_covering_column():
    # A labelled cell is measured where it prints, in its slot box or its sheet column (R-13): a
    # cell that prints in neither leaves the measure nothing to read, and Complete would fail for
    # every filer who answers its line Yes.
    limits = json.loads((settings.FORM_SCHEMAS_DIRECTORY / "form_107.limits.json").read_text())
    schema = load_schema("form_107")
    printed = {f.binding for f in schema.fields if f.repeat and f.binding}
    for group in schema.groups.values():
        for column in group.sheet.columns if group.sheet is not None else ():
            printed.add(column.binding)
            printed.update(column.covers or ())
    # Line 6's and line 20's Other words print through the computed other_words (affairs_fit's
    # table, which the measure reads too)
    unprinted = []
    for key in limits["caps"]:
        list_name, cell = key.split(".")
        cell = _PRINTED_AS.get((list_name, cell), cell)
        if f"affairs.{list_name}[].{cell}" not in printed:
            unprinted.append(key)
    assert unprinted == []


PART_2_ROW_BOX = re.compile(
    r"affairs\.l(\d+)_(?:rows\[\]\.\w+|sole_proprietor|llc|partner|officer|owner)"
)
PART_2_ANSWER = re.compile(r"affairs\.l(\d+)_answer")


def test_every_part_2_box_is_gated_by_its_own_lines_yes():
    # A row box prints only under its own line's Yes (spec §9.4, DIG-70): before 4g, 73 carried
    # boxes were gated by another question's answer. The Yes/No boxes, and line 26's derived No,
    # print the answer itself, so nothing gates them.
    fields = load_schema("form_107").fields
    row_boxes = [
        (int(match[1]), f)
        for f in fields
        if (match := PART_2_ROW_BOX.fullmatch(f.binding or "")) and int(match[1]) >= 13
    ]
    assert [
        (f.pdf_field, f.tag, f.conditional_on)
        for line, f in row_boxes
        if f.conditional_on != f"affairs_l{line}_rows"
    ] == []
    answers = [
        f
        for f in fields
        if (match := PART_2_ANSWER.fullmatch(f.binding or "")) and int(match[1]) >= 13
    ]
    line_26_no = [f for f in fields if f.rule == "affairs_line_26_no"]
    assert [f.pdf_field for f in answers + line_26_no if f.conditional_on is not None] == []
    assert {line for line, _ in row_boxes} == set(range(13, 29))
