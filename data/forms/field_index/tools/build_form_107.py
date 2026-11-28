"""
Writes Form 107 (Statement of Financial Affairs for Individuals Filing for Bankruptcy)'s schema,
its addendum rows in `step2_verification.json` and `form_107.limits.json`, the caps on the texts
lines 1-12 print and the words naming each in a too-long detail (forms step 4f-ii, Task 2).

Run it with the backend's Python, the one with the backend's requirements installed, since the
choices come from the field index through `export_state()` and the caps are measured with the
filler's own text_fit. From `backend/`:

    python ../data/forms/field_index/tools/build_form_107.py

It puts `backend/` on the path and sets up Django itself (`config.settings.test` unless
DJANGO_SETTINGS_MODULE names another), so it needs no database. It does need the backend's
environment (the secret key and the field encryption key the test settings read, as for pytest).
`build_form_107.py render` is the image check's (Task 3).

Never hand-edit `form_107.json`, `form_107.limits.json` or its rows: change this tool and run it
again. test_form_107_generator.py fails on any difference.

Lines 1-12 are written from the tables below. Each box is found in the committed index
(`b_107_0425-form.index.json`) by full name, a shared name's widget by its tag, and each box's
export state is read from its index on-state, never spelt by hand (CODE-5); a Yes/No pair's
answers are told apart by the words the form prints beside each box. Lines 2 and 5-11 print
`affairs.<list>[]` rows in the form's boxes, then on an attached sheet numbered by the line
(R-7); line 12's statement prints on a sheet alone. Lines 13-28 and page 12 are carried byte for
byte from `form_107_carried.json`, frozen from the 228371f schema (R-18), until step 11 (4g)
writes them. Debtor 2's 41 boxes on lines 1-12, the four "Same as Debtor 1" boxes, Debtor 2's
name, the case number and the amended-filing box stay unbound (P10, R-36).

The caps (4f-ii-R9) are one per labelled row cell, keyed "<list>.<cell>", each measured on every
slot box its binding fills and the narrowest kept: a one-line box by `build_form_101a.py`'s
formula, a multi-line box by half its lines' worth, as `build_form_108.py` measures them. Line
9's case title is its two boxes' caps added (4f-ii-R10, R-EXPLAIN's precedent).

Like the other schema tools it copies `field()`, `dumps()`, `_cap()` and `_narrowest()`
(`build_form_108.py`) rather than importing them: the tools folder isn't a package.
"""

import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INDEX_DIR = ROOT / "data" / "forms" / "field_index"
SCHEMAS_DIR = ROOT / "data" / "forms" / "schemas"
PDFS = ROOT / "data" / "forms" / "pdfs"
ADDENDUM = INDEX_DIR / "audit" / "step2_verification.json"
CARRIED = Path(__file__).resolve().with_name("form_107_carried.json")

FORM_TYPE = "form_107"
TEMPLATE = "b_107_0425-form.pdf"

# The words Form 107's sheets print that the form doesn't (OC §7, R-20, R-44): the owner's, as
# written (F7). The engine adds "(attached sheet)" to each title.
# DRAFT: counsel C-41
AFFAIRS_SHEET_TITLE = "Official Form 107, Statement of Financial Affairs, line {n}"
# DRAFT: counsel C-41
AFFAIRS_SHEET_TITLE_L5_CURRENT = (
    "Official Form 107, Statement of Financial Affairs, line 5, current year"
)
# DRAFT: counsel C-41
AFFAIRS_SHEET_TITLE_L5_LAST = (
    "Official Form 107, Statement of Financial Affairs, line 5, last calendar year"
)
# DRAFT: counsel C-41
AFFAIRS_SHEET_TITLE_L5_PRIOR = (
    "Official Form 107, Statement of Financial Affairs, line 5, the calendar year before that"
)
# DRAFT: counsel C-41
AFFAIRS_L12_SHEET_COLUMN = "Statement for line 12"
# DRAFT: counsel C-41
AFFAIRS_SHEET_COLUMN_ADDRESS = "Address"
# DRAFT: counsel C-41
AFFAIRS_SHEET_COLUMN_CREDITOR = "Creditor's name and address"
# DRAFT: counsel C-41
AFFAIRS_SHEET_COLUMN_INSIDER = "Insider's name and address"
# DRAFT: counsel C-41
AFFAIRS_SHEET_COLUMN_COURT = "Court or agency's name and address"

# The too-long detail's words for each capped row cell (OC §5, 4f-ii-R9): only these are capped.
CELL_LABELS = {
    # DRAFT: counsel C-41
    "l2_rows.street": "line 2's street",
    # DRAFT: counsel C-41
    "l2_rows.street_2": "line 2's second street line",
    # DRAFT: counsel C-41
    "l2_rows.city": "line 2's city",
    # DRAFT: counsel C-41
    "l5_current_rows.source": "line 5's source for this year",
    # DRAFT: counsel C-41
    "l5_last_rows.source": "line 5's source for last calendar year",
    # DRAFT: counsel C-41
    "l5_prior_rows.source": "line 5's source for the calendar year before that",
    # DRAFT: counsel C-41
    "l6_rows.name": "line 6's creditor's name",
    # DRAFT: counsel C-41
    "l6_rows.street": "line 6's street",
    # DRAFT: counsel C-41
    "l6_rows.street_2": "line 6's second street line",
    # DRAFT: counsel C-41
    "l6_rows.city": "line 6's city",
    # DRAFT: counsel C-41
    "l6_rows.other_text": "line 6's other reason for the payment",
    # DRAFT: counsel C-41
    "l7_rows.name": "line 7's insider's name",
    # DRAFT: counsel C-41
    "l7_rows.street": "line 7's street",
    # DRAFT: counsel C-41
    "l7_rows.street_2": "line 7's second street line",
    # DRAFT: counsel C-41
    "l7_rows.city": "line 7's city",
    # DRAFT: counsel C-41
    "l7_rows.reason": "line 7's reason for the payment",
    # DRAFT: counsel C-41
    "l8_rows.name": "line 8's insider's name",
    # DRAFT: counsel C-41
    "l8_rows.street": "line 8's street",
    # DRAFT: counsel C-41
    "l8_rows.street_2": "line 8's second street line",
    # DRAFT: counsel C-41
    "l8_rows.city": "line 8's city",
    # DRAFT: counsel C-41
    "l8_rows.reason": "line 8's reason for the payment",
    # DRAFT: counsel C-41
    "l9_rows.case_title": "line 9's case title",
    # DRAFT: counsel C-41
    "l9_rows.case_number": "line 9's case number",
    # DRAFT: counsel C-41
    "l9_rows.nature": "line 9's nature of the case",
    # DRAFT: counsel C-41
    "l9_rows.court_name": "line 9's court name",
    # DRAFT: counsel C-41
    "l9_rows.court_street": "line 9's court street",
    # DRAFT: counsel C-41
    "l9_rows.court_city": "line 9's court city",
    # DRAFT: counsel C-41
    "l10_rows.name": "line 10's creditor's name",
    # DRAFT: counsel C-41
    "l10_rows.street": "line 10's street",
    # DRAFT: counsel C-41
    "l10_rows.street_2": "line 10's second street line",
    # DRAFT: counsel C-41
    "l10_rows.city": "line 10's city",
    # DRAFT: counsel C-41
    "l10_rows.property": "line 10's description of the property",
    # DRAFT: counsel C-41
    "l11_rows.name": "line 11's creditor's name",
    # DRAFT: counsel C-41
    "l11_rows.street": "line 11's street",
    # DRAFT: counsel C-41
    "l11_rows.street_2": "line 11's second street line",
    # DRAFT: counsel C-41
    "l11_rows.city": "line 11's city",
    # DRAFT: counsel C-41
    "l11_rows.action": "line 11's description of the action",
}
# Line 9's case title prints across two boxes, so its cap is both boxes' (4f-ii-R10).
CASE_TITLE_HALVES = ("affairs.l9_rows[].case_title_1", "affairs.l9_rows[].case_title_2")

# Measuring letters, as build_form_101a.py: digits for every text.
TEXT_LETTERS = "0123456789"

# A Yes/No pair's answers, by the first word the form prints beside each box ("No. Go to line
# 7." is No).
YES_NO = {"no": "No", "yes": "Yes"}

_ADDRESS = ("street", "street_2", "city", "state", "zip")
_PAYMENT = (*_ADDRESS, "date_1", "date_2", "date_3", "paid", "owed")
_PAID_FOR = ("mortgage", "car", "credit_card", "loan", "vendors", "other")
_WHAT_HAPPENED = ("repossessed", "foreclosed", "garnished", "attached")
_COURT = ("court_name", "court_street", "court_city", "court_state", "court_zip")


def _covers(list_name, cells):
    return [f"affairs.{list_name}[].{cell}" for cell in cells]


def _column(label, list_name, cell, width, covers=None):
    column = {"label": label, "binding": f"affairs.{list_name}[].{cell}", "width": width}
    if covers is not None:
        column["covers"] = _covers(list_name, covers)
    return column


def _payment_columns(list_name, party_label, last_label):
    """Lines 6-8's columns: the party, the dates, the two amounts, then the line's last column."""
    return [
        _column(party_label, list_name, "name_and_address", 150, ("name", *_ADDRESS)),
        _column("Dates of payment", list_name, "dates", 78, ("date_1", "date_2", "date_3")),
        _column("Total amount paid", list_name, "paid", 70),
        _column("Amount you still owe", list_name, "owed", 70),
        last_label,
    ]


# Each line's attached sheet (R-7): the form's own column words beside the owner's (R-44). A sheet
# whose line reaches "10.9999" widens its line column so every row's line prints whole (E007).
GROUPS = {
    "f107_l2": {
        "number": "2.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=2),
            "columns": [
                _column(AFFAIRS_SHEET_COLUMN_ADDRESS, "l2_rows", "address", 300, _ADDRESS),
                _column("From", "l2_rows", "from", 84),
                _column("To", "l2_rows", "to", 84),
            ],
        },
    },
    **{
        f"f107_l5_{period}": {
            "number": "5.{n}",
            "sheet": {
                "title": title,
                "columns": [
                    _column("Sources of income", f"l5_{period}_rows", "source", 318),
                    _column("Gross income from each source", f"l5_{period}_rows", "amount", 150),
                ],
            },
        }
        for period, title in (
            ("current", AFFAIRS_SHEET_TITLE_L5_CURRENT),
            ("last", AFFAIRS_SHEET_TITLE_L5_LAST),
            ("prior", AFFAIRS_SHEET_TITLE_L5_PRIOR),
        )
    },
    "f107_l6": {
        "number": "6.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=6),
            "columns": _payment_columns(
                "l6_rows",
                AFFAIRS_SHEET_COLUMN_CREDITOR,
                _column(
                    "Was this payment for…", "l6_rows", "paid_for", 100, (*_PAID_FOR, "other_text")
                ),
            ),
        },
    },
    **{
        f"f107_l{line}": {
            "number": f"{line}.{{n}}",
            "sheet": {
                "title": AFFAIRS_SHEET_TITLE.format(n=line),
                "columns": _payment_columns(
                    f"l{line}_rows",
                    AFFAIRS_SHEET_COLUMN_INSIDER,
                    _column("Reason for this payment", f"l{line}_rows", "reason", 100),
                ),
            },
        }
        for line in (7, 8)
    },
    "f107_l9": {
        "number": "9.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=9),
            "columns": [
                _column(
                    "Case title", "l9_rows", "case_title", 110, ("case_title_1", "case_title_2")
                ),
                _column("Case number", "l9_rows", "case_number", 84),
                _column("Nature of the case", "l9_rows", "nature", 84),
                _column(AFFAIRS_SHEET_COLUMN_COURT, "l9_rows", "court", 122, _COURT),
                _column("Status of the case", "l9_rows", "status", 68),
            ],
        },
    },
    "f107_l10": {
        "number": "10.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=10),
            "line_width": 42,
            "columns": [
                _column(
                    AFFAIRS_SHEET_COLUMN_CREDITOR,
                    "l10_rows",
                    "name_and_address",
                    130,
                    ("name", *_ADDRESS),
                ),
                _column("Describe the property", "l10_rows", "property", 110),
                _column("Date", "l10_rows", "date", 60),
                _column("Value of the property", "l10_rows", "value", 62),
                _column("Explain what happened", "l10_rows", "what_happened", 100, _WHAT_HAPPENED),
            ],
        },
    },
    "f107_l11": {
        "number": "11.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=11),
            "line_width": 42,
            "columns": [
                _column(
                    AFFAIRS_SHEET_COLUMN_CREDITOR,
                    "l11_rows",
                    "name_and_address",
                    140,
                    ("name", *_ADDRESS),
                ),
                _column("Describe the action the creditor took", "l11_rows", "action", 130),
                _column("Date action was taken", "l11_rows", "date", 60),
                _column("Amount", "l11_rows", "amount", 62),
                _column("Last 4 digits of account number", "l11_rows", "last_4", 70),
            ],
        },
    },
    "f107_l12": {
        "number": "12.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=12),
            "line_width": 42,
            "columns": [_column(AFFAIRS_L12_SHEET_COLUMN, "l12_statement", "text", 462)],
        },
    },
}

# Each row group's slots: (group, the form's line, its list, the rows' letters as the box names
# spell them, {cell: (the box's full name with {row} for its letter, its words in the schema)}).
SLOT_GROUPS = [
    (
        "f107_l2",
        2,
        "l2_rows",
        "bc",
        {
            "street": ("Street address 1{row} Debtor 1", "Number Street"),
            "street_2": ("Street address 2{row} Debtor 1", "Number Street, second line"),
            "city": ("City 1{row} Debtor1", "City"),
            "state": ("State 1{row} Debtor1", "State"),
            "zip": ("ZIP Code 1{row} Debtor 1", "ZIP Code"),
            "from": ("Date from 1{row} Debtor1", "Dates Debtor 1 lived there, From"),
            "to": ("Date to 1{row} Debtor1", "Dates Debtor 1 lived there, To"),
        },
    ),
    *(
        (
            f"f107_l5_{period}",
            5,
            f"l5_{period}_rows",
            letters,
            {
                "source": ("Income source 5{row} Debtor 1", f"{words}: Sources of income"),
                "amount": ("Income 5{row} Debtor 1", f"{words}: Gross income from each source"),
            },
        )
        for period, letters, words in (
            ("current", "abc", "This year"),
            ("last", "def", "Last calendar year"),
            ("prior", "ghi", "The calendar year before that"),
        )
    ),
    (
        "f107_l6",
        6,
        "l6_rows",
        "123",
        {
            "name": ("Creditors Name {row}", "Creditor’s Name"),
            "street": ("Creditors address a {row}", "Number Street"),
            "street_2": ("Creditors address b {row}", "Number Street, second line"),
            "city": ("Creditors City {row}", "City"),
            "state": ("Creditors State {row}", "State"),
            "zip": ("Creditors ZIP Code {row}", "ZIP Code"),
            "date_1": ("Creditors payment Date {row}a", "Dates of payment, first"),
            "date_2": ("Creditors payment Date {row}b", "Dates of payment, second"),
            "date_3": ("Creditors payment Date {row}c", "Dates of payment, third"),
            "paid": ("Creditors amount paid {row}", "Total amount paid"),
            "owed": ("Creditors amount owe {row}", "Amount you still owe"),
            "mortgage": ("check mortgage {row}", "Was this payment for…: Mortgage"),
            "car": ("check car {row}", "Was this payment for…: Car"),
            "credit_card": ("check credit card {row}", "Was this payment for…: Credit card"),
            "loan": ("check loan {row}", "Was this payment for…: Loan repayment"),
            "vendors": ("check vendors {row}", "Was this payment for…: Suppliers or vendors"),
            "other": ("check other {row}", "Was this payment for…: Other"),
            "other_text": ("Other {row}", "Was this payment for…: Other, its words"),
        },
    ),
    *(
        (
            f"f107_l{line}",
            line,
            f"l{line}_rows",
            "ab",
            {
                "name": (f"Insider Name {line}{{row}}", "Insider’s Name"),
                "street": (f"Insiders address {line}{{row}}", "Number Street"),
                "street_2": (f"Insiderss address2 {line}{{row}}", "Number Street, second line"),
                "city": (f"Insiders City {line}{{row}}", "City"),
                "state": (f"Insiders State {line}{{row}}", "State"),
                "zip": (f"Insiders ZIP Code {line}{{row}}", "ZIP Code"),
                "date_1": (f"Insiders payment Date1 {line}{{row}}", "Dates of payment, first"),
                "date_2": (f"Insiders payment Date2 {line}{{row}}", "Dates of payment, second"),
                "date_3": (f"Insiders payment Date3 {line}{{row}}", "Dates of payment, third"),
                "paid": (f"Insiders amount paid {line}{{row}}", "Total amount paid"),
                "owed": (f"Insiders amount owe {line}{{row}}", "Amount you still owe"),
                "reason": (f"Insider reason of pay {line}{{row}}", "Reason for this payment"),
            },
        )
        for line in (7, 8)
    ),
    (
        "f107_l9",
        9,
        "l9_rows",
        "ab",
        {
            "case_title_1": ("Case title1 9{row}", "Case title, first line"),
            "case_title_2": ("Case title2 9{row}", "Case title, second line"),
            "case_number": ("Case number 9{row}", "Case number"),
            "nature": ("Case nature 9{row}", "Nature of the case"),
            "court_name": ("Court Name 9{row}", "Court Name"),
            "court_street": ("Court address 9{row}", "Court or agency, Number Street"),
            "court_city": ("Court City 9{row}", "Court or agency, City"),
            "court_state": ("Court State 9{row}", "Court or agency, State"),
            "court_zip": ("Court ZIP Code 9{row}", "Court or agency, ZIP Code"),
            "status": ("check9{row}", "Status of the case"),
        },
    ),
    (
        "f107_l10",
        10,
        "l10_rows",
        "ab",
        {
            "name": ("Creditors Name 10{row}", "Creditor’s Name"),
            "street": ("Creditors address 10{row}", "Number Street"),
            "street_2": ("Creditors address2 10{row}", "Number Street, second line"),
            "city": ("Creditors City 10{row}", "City"),
            "state": ("Creditors State 10{row}", "State"),
            "zip": ("Creditors ZIP Code 10{row}", "ZIP Code"),
            "property": ("Describe property 10{row}", "Describe the property"),
            "date": ("Creditor Date3 10{row}", "Date"),
            "value": ("Property value 10{row}", "Value of the property"),
            "repossessed": ("check10{row}1", "Explain what happened: repossessed"),
            "foreclosed": ("check10{row}2", "Explain what happened: foreclosed"),
            "garnished": ("check10{row}3", "Explain what happened: garnished"),
            "attached": ("check10{row}4", "Explain what happened: attached, seized, or levied"),
        },
    ),
    (
        "f107_l11",
        11,
        "l11_rows",
        "1",
        {
            "name": ("Creditors Name 11", "Creditor’s Name"),
            "street": ("Creditors address 11", "Number Street"),
            "street_2": ("Creditors address2 11", "Number Street, second line"),
            "city": ("Creditors City 11", "City"),
            "state": ("Creditors State 11", "State"),
            "zip": ("Creditors ZIP Code 11", "ZIP Code"),
            "action": ("Describe action 11", "Describe the action the creditor took"),
            "date": ("Creditor Date 11", "Date action was taken"),
            "amount": ("Amount 11", "Amount"),
            "last_4": ("account number 11", "Last 4 digits of account number"),
        },
    ),
]
# Row b's ZIP box is one name drawn on line 7 and again on line 8 (P9, R-10): (group, row, cell)
# → (the name, its widget's tag).
SLOT_BOXES = {
    ("f107_l7", 2, "zip"): ("Insiders ZIP Code 7b", "T28"),
    ("f107_l8", 2, "zip"): ("Insiders ZIP Code 7b", "T54"),
}
STATUS_WORDS = {"pending": "Pending", "on_appeal": "On appeal", "concluded": "Concluded"}

# Line 4's grid: each period's words, its tick boxes (wages, then business), its total box and,
# for the two calendar years, its year box's tag.
L4_PERIODS = [
    ("current", "this year", ("check4a Debtor 1", "check4b Debtor 1"), "Income 4a Debtor 1"),
    ("last", "last calendar year", ("check4c Debtor 1", "check4d Debtor 1"), "Income 4b Debtor 1"),
    (
        "prior",
        "the calendar year before that",
        ("check4e Debtor 1", "check4f Debtor 1"),
        "Income 4c Debtor 1",
    ),
]
# The two year boxes are each one name drawn beside line 4's figures and again beside line 5's
# (R-6): (name, tag) → (the rule that prints it, its words).
YEAR_BOXES = {
    ("Year from 4b Debtor1", "T15"): ("affairs_l4_last_year", "Line 4: last calendar year's year"),
    ("Year from 4c Debtor1", "T22"): (
        "affairs_l4_prior_year",
        "Line 4: the calendar year before that's year",
    ),
    ("Year from 4b Debtor1", "T47"): ("affairs_l5_last_year", "Line 5: last calendar year's year"),
    ("Year from 4c Debtor1", "T56"): (
        "affairs_l5_prior_year",
        "Line 5: the calendar year before that's year",
    ),
}

# The rows written before 4f-ii, re-emitted as they were: the header's name, line 6's pair (4d)
# and page 12's paid-help pair, which the carried bindings keep.
KEPT_EVIDENCE = {
    ("check6", "derived:debt_nature_consumer"): (
        "Field index: check6 p3 T6 line 6 'Are either Debtor 1’s or Debtor 2’s debts "
        "primarily consumer debts?', state /yes ('Yes. Debtor 1 or Debtor 2 or both have "
        "primarily consumer debts.'), sampled_ok; T3 is the No box. Bound @3:T6, marked for "
        "legal review, its rule in ANSWER_BOX_RULES. check6a and check6b stay blank. Step 4 "
        "spec §5.3 (S:176): the box prints Form 101 line 16's answer (debt_nature). Ruling "
        "R-D6 and 4d-R7: the name is drawn twice, each widget its own box, so each answer has"
        " its own tagged binding through the line 16a rules' aliases. The consumer box prints"
        " only for the filer's own `consumer`; the other for `business` or `neither`; an "
        "unanswered line 16 ticks neither."
    ),
    ("check6", "derived:debt_nature_not_consumer"): (
        "Field index: check6 p3 T3 line 6 'Are either Debtor 1’s or Debtor 2’s debts "
        "primarily consumer debts?', state /no ('No. Neither Debtor 1 nor Debtor 2 has "
        "primarily consumer debts.'), sampled_ok; T6 is the Yes box. Bound @3:T3, not marked "
        "for legal review. check6a and check6b stay blank. Step 4 spec §5.3 (S:176): the box "
        "prints Form 101 line 16's answer (debt_nature). Ruling R-D6 and 4d-R7: the name is "
        "drawn twice, each widget its own box, so each answer has its own tagged binding "
        "through the line 16a rules' aliases. The consumer box prints only for the filer's "
        "own `consumer`; the other for `business` or `neither`; an unanswered line 16 ticks "
        "neither."
    ),
    ("check30", "asked:answer:form_101.paid_non_attorney_preparer"): (
        "Field index: check30 p12 'Did you pay or agree to pay someone who is not an attorney"
        " to help you fill out bankruptcy forms?', states /no ('No') and /yes ('Yes.'), "
        "adjudicated. Owner's answer Q12 (step 2 spec §3, §6.3): DigniFi is free, so it is "
        "not a petition preparer; each filer answers the form's own question, and the paid-"
        "help answer prints on 101 Check Box26, 106Dec check1 and 107 check30."
    ),
    ("Name of person agreed to pay", "asked:answer:form_101.preparer_name"): (
        "Field index: Name of person agreed to pay p12 'Yes. Name of person (attach Official "
        "Form 119)' (tooltip 'Name of person to help fill out forms (not an attorney)'), "
        "adjudicated. The audit's row judged a separate answer, "
        "form_107.Name_of_person_agreed_to_pay. Owner's answer Q12 (step 2 spec §3, §6.3): "
        "the filer names their paid helper once, in answer:form_101.preparer_name, which "
        "prints on the three name boxes (101, 106Dec, 107)."
    ),
    ("Debtor 1", "derived:full_name"): (
        "Field index: Debtor 1, 'Debtor 1', one field with a text widget in the header of "
        "each of pages 1-12 (basis header, so not a checked basis). Step 2 spec §6.4 and "
        "Appendix A.11: the header name prints on every page. The audit's 'Debtor 2' row, "
        "confirmed in verification.json, found this key on the spouse's box and names 'Debtor"
        " 1' as its correct target, so the moved-here join would assert this box too; the row"
        " is kept per Ruling T0-b (A.14 counts it ADD). The audit has no row on this box."
    ),
}

# Why each binding prints what it does, by its rule or its asked binding's key.
BASIS = {
    "line1_marital_status": (
        "Prints the filer's Income step line 1 answer: Not married, or Married for each of the "
        "three married answers (R-17); neither box while unanswered"
    ),
    "form_107_line_3_no": (
        "Ticks No from Schedule H line 2's answers on the Codebtors step: no community property "
        "state, or one lived in without the spouse (P8, R-16)"
    ),
    "form_107_line_3_yes": (
        "Ticks Yes only when both of Schedule H line 2's answers are Yes (P8, R-16); line 5's "
        "Yes, another widget of the name, is its own binding (P9, R-10)"
    ),
    "affairs_tick": (
        "Ticks the source under line 4's Yes when its figure is typed as one, $0 included "
        "(B17); the template's on-state for a ticked source is literally 'no'"
    ),
    "affairs_total": (
        "Prints the period's typed figures added, to the cent, under line 4's Yes; blank with "
        "none or while one is malformed (B47)"
    ),
    "affairs_year": (
        "Prints the year before the stored label year (or two before), only under its own "
        "line's Yes (R-4, R-6); the name is drawn beside line 4 and line 5, one binding a widget"
    ),
    "affairs_line_5_no": "Ticks line 5's No only for the filer's own No",
    "affairs.l5_answer": (
        "Ticks line 5's Yes only for the filer's own Yes; the box is a widget of check3, so it "
        "is tagged apart from line 3's two (P9, R-10)"
    ),
    "affairs_l6_consumer_answer": (
        "Prints line 6's answer in the $600 question's boxes only while Form 101 line 16 is "
        "consumer and the answer was given under that question (R-5)"
    ),
    "affairs_l6_other_answer": (
        "Prints line 6's answer in the $8,575 question's boxes only while Form 101 line 16 is "
        "business or neither and the answer was given under that question (R-5)"
    ),
    "answer": "Prints the filer's own answer: neither box while unanswered (S:773)",
}


def field(
    pdf_field,
    kind,
    page,
    label,
    *,
    rule=None,
    binding=None,
    choices=None,
    group=None,
    tag=None,
    conditional_on=None,
    legal_review=False,
):
    out = {"pdf_field": pdf_field}
    if tag is not None:
        out["tag"] = tag
    out |= {"type": kind, "source": "derived" if rule else "asked"}
    if choices is not None:
        out["choices"] = choices
    out |= {
        "page": page,
        "label": label,
        "required": False,
        "conditional_on": conditional_on,
        "value": None,
        "rule": rule,
        "ingest_key": None,
        "binding": binding,
        "repeat": group[0] if group else None,
        "repeat_capacity": group[1] if group else None,
        "row": group[2] if group else None,
        "legal_review": legal_review,
    }
    return out


KIND = {"Text": "text", "CheckBox": "checkbox", "RadioButton": "radio", "ComboBox": "choice"}


def export_state(on_state):
    """The index's on-state as the PDF's export state, through the forms app's own decoder."""
    from apps.forms.field_index import export_state as decode

    return decode(on_state)


def _named(index, name, tag=None):
    found = [r for r in index if r["full_name"] == name and tag in (None, r["tag"])]
    if not found:
        sys.exit(f"no index row named {name!r}" + (f" tagged {tag}" if tag else ""))
    return found


def _choices(widgets, answers):
    """Each answer's export state, read off the box whose printed words start with its words (a
    Yes/No pair) or are its words (line 9's statuses), so an answer ticks the box the form prints
    its words beside."""
    choices = {}
    for answer, words in answers.items():
        boxes = [
            w
            for w in widgets
            if w["option_text"] == words or w["option_text"].split(".")[0] == words
        ]
        if len(boxes) != 1:
            sys.exit(f"{widgets[0]['full_name']!r} has {len(boxes)} boxes for {words!r}")
        choices[answer] = export_state(boxes[0]["on_state"])
    if sorted(choices.values()) != sorted(export_state(w["on_state"]) for w in widgets):
        sys.exit(f"{widgets[0]['full_name']!r}'s states aren't one an answer")
    return choices


def _one_box(widgets):
    """A single box's {"true": its export state}."""
    (widget,) = widgets
    return {"true": export_state(widget["on_state"])}


def _line1_choices(widgets):
    """Line 1's two boxes: Not married, and Married for each married answer."""
    married = _choices(widgets, {"married": "Married", "not_married": "Not married"})
    # DRAFT: counsel C-41 (R-17): a married filer living apart from the spouse is Married here,
    # as Form 122A-1 line 1 counts "married and your spouse is not filing with you".
    return {
        "not_married": married["not_married"],
        "married_spouse_filing": married["married"],
        "married_together": married["married"],
        "married_separately": married["married"],
    }


def _single(index, name, kind, label, *, tag=None, **spec):
    widgets = _named(index, name, tag)
    pages = {w["page"] for w in widgets}
    if len(pages) != 1:
        sys.exit(f"{name!r} is on pages {sorted(pages)}: give its tag")
    return field(name, kind, pages.pop(), label, tag=tag, **spec), widgets


def _answer(index, name, line, binding=None, rule=None):
    """A line's Yes/No pair."""
    widgets = _named(index, name)
    spec, _ = _single(
        index,
        name,
        "checkbox",
        f"Line {line}: the filer's answer",
        binding=binding,
        rule=rule,
        choices=_choices(widgets, YES_NO),
    )
    return spec, widgets


def _slot(index, group, line, capacity, row, list_name, cell, name, words):
    name, tag = SLOT_BOXES.get((group, row, cell), (name, None))
    widgets = _named(index, name, tag)
    kinds = {w["type"] for w in widgets}
    pages = {w["page"] for w in widgets}
    if len(kinds) != 1 or len(pages) != 1:
        sys.exit(f"{name!r} is on {sorted(pages)} as {sorted(kinds)}")
    kind = KIND[kinds.pop()]
    choices = None
    if cell == "status":
        choices = _choices(widgets, STATUS_WORDS)
    elif kind == "checkbox":
        choices = _one_box(widgets)
    spec = field(
        name,
        kind,
        pages.pop(),
        f"Line {line}, row {row}: {words}",
        binding=f"affairs.{list_name}[].{cell}",
        choices=choices,
        group=(group, capacity, row),
        tag=tag,
        conditional_on=f"affairs_l{line}_rows",
    )
    return spec, widgets


def _header(index):
    """The filer's name on every page (one untagged binding fills each widget) and the court."""
    placed = []
    for name, kind, rule, words in (
        ("Debtor 1", "text", "full_name", "Debtor 1"),
        ("Bankruptcy District Information", "choice", "district_name", "District Information"),
    ):
        widgets = _named(index, name)
        placed.append((field(name, kind, widgets[0]["page"], words, rule=rule), widgets))
    return placed


def _slots(index, group, line, list_name, letters, cells):
    placed = []
    for row, letter in enumerate(letters, start=1):
        for cell, (name, words) in cells.items():
            placed.append(
                _slot(
                    index,
                    group,
                    line,
                    len(letters),
                    row,
                    list_name,
                    cell,
                    name.format(row=letter),
                    words,
                )
            )
    return placed


def _line_4(index):
    placed = [_answer(index, "check4", 4, binding="affairs.l4_answer")]
    for period, words, ticks, total in L4_PERIODS:
        for box, kind in zip(ticks, ("wages", "business"), strict=True):
            widgets = _named(index, box)
            spec, _ = _single(
                index,
                box,
                "checkbox",
                f"Line 4: {words}, {widgets[0]['option_text']}",
                rule=f"affairs_l4_{period}_{kind}_tick",
                choices=_one_box(widgets),
            )
            placed.append((spec, widgets))
        placed.append(
            _single(
                index,
                total,
                "text",
                f"Line 4: {words}, gross income",
                rule=f"affairs_l4_{period}_total",
            )
        )
    for (name, tag), (rule, words) in YEAR_BOXES.items():
        if rule.startswith("affairs_l4_"):
            placed.append(_single(index, name, "text", words, tag=tag, rule=rule))
    return placed


def _line_5(index):
    no_box = _named(index, "check5")
    yes_box = _named(index, "check3", "T26")
    placed = [
        _single(
            index,
            "check5",
            "checkbox",
            f"Line 5: {no_box[0]['option_text']}",
            rule="affairs_line_5_no",
            choices=_one_box(no_box),
        ),
        _single(
            index,
            "check3",
            "checkbox",
            f"Line 5: {yes_box[0]['option_text']}",
            tag="T26",
            binding="affairs.l5_answer",
            choices=_one_box(yes_box),
        ),
    ]
    for group, line, list_name, letters, cells in SLOT_GROUPS:
        if line == 5:
            placed += _slots(index, group, line, list_name, letters, cells)
    for (name, tag), (rule, words) in YEAR_BOXES.items():
        if rule.startswith("affairs_l5_"):
            placed.append(_single(index, name, "text", words, tag=tag, rule=rule))
    return placed


def _line_6(index):
    placed = []
    # The pair 4d built for Form 101 line 16 (4d-R7), kept as it was.
    for tag, rule, legal_review in (
        ("T6", "debt_nature_consumer", True),
        ("T3", "debt_nature_not_consumer", False),
    ):
        widgets = _named(index, "check6", tag)
        placed.append(
            _single(
                index,
                "check6",
                "checkbox",
                f"Line 6: {widgets[0]['option_text']}",
                tag=tag,
                rule=rule,
                choices=_one_box(widgets),
                legal_review=legal_review,
            )
        )
    for name, rule, words in (
        ("check6b", "affairs_l6_consumer_answer", "Line 6, consumer debts: the filer's answer"),
        ("check6a", "affairs_l6_other_answer", "Line 6, other debts: the filer's answer"),
    ):
        widgets = _named(index, name)
        spec, _ = _single(
            index, name, "checkbox", words, rule=rule, choices=_choices(widgets, YES_NO)
        )
        placed.append((spec, widgets))
    return placed


def _rows_of(index, line):
    placed = []
    for group, group_line, list_name, letters, cells in SLOT_GROUPS:
        if group_line == line:
            placed += _slots(index, group, line, list_name, letters, cells)
    return placed


def _placed(index):
    """(field, its index rows) for every binding this tool writes, in the schema's order."""
    placed = _header(index)
    widgets = _named(index, "check1")
    spec, _ = _single(
        index,
        "check1",
        "checkbox",
        "Line 1: What is your current marital status?",
        rule="line1_marital_status",
        choices=_line1_choices(widgets),
    )
    placed.append((spec, widgets))
    placed.append(_answer(index, "check2", 2, binding="affairs.l2_answer"))
    placed += _rows_of(index, 2)
    for tag, rule in (("T42", "form_107_line_3_no"), ("T43", "form_107_line_3_yes")):
        widgets = _named(index, "check3", tag)
        placed.append(
            _single(
                index,
                "check3",
                "checkbox",
                f"Line 3: {widgets[0]['option_text']}",
                tag=tag,
                rule=rule,
                choices=_one_box(widgets),
            )
        )
    placed += _line_4(index)
    placed += _line_5(index)
    placed += _line_6(index)
    placed += _rows_of(index, 6)
    for line in (7, 8, 9, 10, 11):
        placed.append(_answer(index, f"check{line}", line, binding=f"affairs.l{line}_answer"))
        placed += _rows_of(index, line)
    placed.append(_answer(index, "check12", 12, binding="affairs.l12_answer"))
    return placed


def schema(index, template_sha256, carried):
    """Form 107's schema: the header and lines 1-12, then lines 13-28 and page 12 as carried."""
    return {
        "form_type": FORM_TYPE,
        "template_filename": TEMPLATE,
        "template_version": template_sha256,
        "groups": GROUPS,
        "fields": [*(spec for spec, _ in _placed(index)), *carried],
    }


def _producer(spec):
    if spec["source"] == "derived":
        return f"derived:{spec['rule']}"
    return f"{spec['source']}:{spec['binding']}"


def _basis(spec):
    """The sentence saying why a binding prints what it does."""
    rule, binding = spec["rule"], spec["binding"]
    if spec["repeat"]:
        line = spec["label"].split(",")[0].removeprefix("Line ")
        return (
            f"Row {spec['row']} of group {spec['repeat']} prints {binding} here, only under line "
            f"{line}'s Yes ({spec['conditional_on']}; S:780), and rows past "
            f"{spec['repeat_capacity']} on its sheet (R-7)"
        )
    if rule and rule.endswith("_tick"):
        return BASIS["affairs_tick"]
    if rule and rule.endswith("_total"):
        return BASIS["affairs_total"]
    if rule and rule.endswith("_year"):
        return BASIS["affairs_year"]
    return BASIS.get(rule or binding, BASIS["answer"])


def _evidence(spec, widgets):
    words = "; ".join(
        f"p{w['page']} {w['tag']}, {w['label']!r}"
        + (f" ({w['option_text']!r}, state {export_state(w['on_state'])})" if w["on_state"] else "")
        + f" ({w['basis']})"
        for w in widgets
    )
    return (
        f"Field index: {spec['pdf_field']} {words}. {_basis(spec)}. Debtor 2's boxes, the "
        "\"Same as Debtor 1\" boxes, the case number and the amended-filing box stay unbound "
        "(P10, R-36). Read by test_form_107_schema.py, test_form_107_prints.py and tier 1."
    )


def _row(spec, evidence):
    return {
        "schema": FORM_TYPE,
        "pdf_field": spec["pdf_field"],
        "producer": _producer(spec),
        "original_verdicts": [],
        "final_verdicts": ["correct"],
        "status": "confirmed",
        "correct_target": spec["pdf_field"],
        "evidence": evidence,
    }


def addendum_rows(index, carried):
    """One confirmed addendum row a binding this tool writes, keyed by (box, the whole binding
    key), in the schema's order; the district keeps its audit row, and of the carried bindings
    only page 12's paid-help pair has a row of its own."""
    rows = []
    for spec, widgets in _placed(index):
        if spec["rule"] == "district_name":
            continue
        kept = KEPT_EVIDENCE.get((spec["pdf_field"], _producer(spec)))
        rows.append(_row(spec, kept or _evidence(spec, widgets)))
    for spec in carried:
        kept = KEPT_EVIDENCE.get((spec["pdf_field"], _producer(spec)))
        if kept:
            rows.append(_row(spec, kept))
    return rows


def _index():
    return json.loads((INDEX_DIR / f"{Path(TEMPLATE).stem}.index.json").read_text())


def build():
    """(the schema, the addendum rows it owns), reading only the repo."""
    _setup_django()
    index = _index()
    sha256 = hashlib.sha256((PDFS / TEMPLATE).read_bytes()).hexdigest()
    carried = json.loads(CARRIED.read_text())
    return schema(index, sha256, carried), addendum_rows(index, carried)


def owned(row):
    return row["schema"] == FORM_TYPE


def merged(existing, ours):
    """existing with our rows put at the first Form 107 row's place, else at the end."""
    at = next((i for i, r in enumerate(existing) if owned(r)), len(existing))
    before = [r for r in existing[:at] if not owned(r)]
    after = [r for r in existing[at:] if not owned(r)]
    return [*before, *ours, *after]


def merged_text(existing_text, rows):
    """The addendum file's text once our rows are merged into it."""
    return dumps(merged(json.loads(existing_text), rows))


def _cap(template, box):
    """As many of the widest digits as fit the box at 6 pt: a line's worth in a one-line box
    (never more than its /MaxLen), half its lines' worth in a multi-line box."""
    from apps.forms.services.text_fit import MIN_SIZE, _leading, _width, font_for, reverse_cmap_for

    font = font_for(template, box.font)
    cmap = reverse_cmap_for(template, box.font)
    widest = max(_width(font, cmap, c, MIN_SIZE) for c in TEXT_LETTERS)
    room = box.width - 4 * box.margin
    if box.multiline:
        lines = math.floor((box.height - 2 * box.margin) / (MIN_SIZE * _leading(font)))
        return math.floor(lines / 2 * room / widest)
    cap = math.floor(room / widest)
    if box.max_len:
        cap = min(cap, box.max_len)
    return cap


def _narrowest(form_schema, binding):
    """The cap of the narrowest drawn box a binding fills on a form, over every slot."""
    from apps.forms.services.widgets import template_widgets

    template = form_schema["template_filename"]
    widgets = template_widgets(template)
    caps = []
    for spec in form_schema["fields"]:
        if spec["binding"] != binding:
            continue
        boxes = [
            w
            for w in widgets
            if w.drawn
            and (w.full_name, w.page) == (spec["pdf_field"], spec["page"])
            and spec.get("tag") in (None, w.tag)
        ]
        if not boxes:
            sys.exit(f"no drawn box for {binding!r} at {spec['pdf_field']!r}")
        caps += [_cap(template, box) for box in boxes]
    if not caps:
        sys.exit(f"{form_schema['form_type']} binds no box to {binding!r}")
    return min(caps)


def limits():
    """Each labelled row cell's cap, keyed "<list>.<cell>", and its too-long words: one key set."""
    built, _ = build()
    caps = {}
    for key in CELL_LABELS:
        list_name, cell = key.split(".")
        halves = CASE_TITLE_HALVES if key == "l9_rows.case_title" else ()
        bindings = halves or (f"affairs.{list_name}[].{cell}",)
        if not all(any(s["binding"] == b for s in built["fields"]) for b in bindings):
            sys.exit(f"no box to cap for {key!r}")
        caps[key] = sum(_narrowest(built, b) for b in bindings)
    return {"caps": caps, "cell_labels": CELL_LABELS}


_SCALAR_ARRAY = re.compile(
    r'^( *(?:"[^"\n]*": )?)\[\n((?: *(?:"(?:[^"\\\n]|\\.)*"|-?\d+(?:\.\d+)?),?\n)+) *\](,?)$', re.M
)


def _on_one_line(match):
    items = [item.strip().rstrip(",") for item in match[2].splitlines()]
    line = f"{match[1]}[{', '.join(items)}]{match[3]}"
    # The repo's prettier joins a list that fits its printWidth, 100 (.prettierrc.json).
    return line if len(line) <= 100 else match[0]


def dumps(data):
    """json.dumps as prettier writes it: a list of scalars that fits a line on one line."""
    return _SCALAR_ARRAY.sub(_on_one_line, json.dumps(data, indent=2, ensure_ascii=False)) + "\n"


def _setup_django():
    import django
    from django.conf import settings

    if not settings.configured:
        sys.path.insert(0, str(ROOT / "backend"))
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")
        django.setup()


def render():
    """The image check's crops (R-19), regenerated and never committed: forms step 4f-ii Task 3."""
    sys.exit("render: the image check is forms step 4f-ii Task 3's")


def main():
    if sys.argv[1:] == ["render"]:
        render()
    built, rows = build()
    (SCHEMAS_DIR / f"{FORM_TYPE}.json").write_text(dumps(built))
    (SCHEMAS_DIR / f"{FORM_TYPE}.limits.json").write_text(dumps(limits()))
    ADDENDUM.write_text(merged_text(ADDENDUM.read_text(), rows))
    print(f"bindings for {FORM_TYPE}: {len(built['fields'])}; addendum rows: {len(rows)}")


if __name__ == "__main__":
    main()
