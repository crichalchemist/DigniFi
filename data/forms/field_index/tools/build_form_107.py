"""
Writes Form 107 (Statement of Financial Affairs for Individuals Filing for Bankruptcy)'s schema,
its addendum rows in `step2_verification.json` and `form_107.limits.json`, the caps on the texts
its rows print and the words naming each in a too-long detail (forms step 4f-ii, Task 2; lines
13-19, 4g-ii Task 3; lines 20-24, Task 4; lines 25-28 and page 12's line 27-28 boxes, Task 5).

Run it with the backend's Python, the one with the backend's requirements installed, since the
choices come from the field index through `export_state()` and the caps are measured with the
filler's own text_fit. From `backend/`:

    python ../data/forms/field_index/tools/build_form_107.py

It puts `backend/` on the path and sets up Django itself (`config.settings.test` unless
DJANGO_SETTINGS_MODULE names another), so it needs no database. It does need the backend's
environment (the secret key and the field encryption key the test settings read, as for pytest).

`build_form_107.py render <out_dir>` is the image check (Task 3, R-19, S:515): it fills Form 107
with a marker in every text box its lines bind (A, B, … Z, AA, AB, … in the schema's order) and,
pass by pass, each box's export states, then crops each bound widget, outlined in red, with its
printed label, at 3×. The builder views every crop and writes the words it reads into `SEEN`, and
each addendum row records the label read, the value placed and the crop's file name. With
`--unseen` it writes only the crops whose widget has no `SEEN` entry yet, after the same fill
passes, so a new line's crops sit alone in the folder (R2-13). The crops and `markers.json` (each
marker's binding) are scratch, never committed.

Never hand-edit `form_107.json`, `form_107.limits.json` or its rows: change this tool and run it
again. test_form_107_generator.py fails on any difference.

Lines 1-28 are written from the tables below. Each box is found in the committed index
(`b_107_0425-form.index.json`) by full name, a shared name's widget by its tag, and each box's
export state is read from its index on-state, never spelt by hand (CODE-5); a Yes/No pair's
answers are told apart by the words the form prints beside each box. Lines 2, 5-11 and 13-28
print `affairs.<list>[]` rows in the form's boxes, then on an attached sheet numbered by the line
(R-7); line 12's statement prints on a sheet alone. Lines 13-28's boxes were placed by name and
rect from the index, never by its labels, which are wrong in places (Ruling 4gii-18), and each was
checked against its crop. The tool writes lines 1-28 and page 12: line 27's third row and line
28, then `PAGE_12_KEPT` (the two signature lines, as they were before 4g, and the paid-help pair,
which reads Review's answers (4i-i)).
Debtor 2's 41 boxes on lines 1-12, the four "Same as Debtor 1" boxes, Debtor 2's name, the case
number and the amended-filing box stay unbound (P10, R-36).

The caps (4f-ii-R9) are one per labelled row cell, keyed "<list>.<cell>", each measured on every
slot box its binding fills and the narrowest kept: a one-line box by `build_form_101a.py`'s
formula, a multi-line box by half its lines' worth, as `build_form_108.py` measures them. Lines
9's and 26's case titles and line 19's trust are each their two boxes' caps added (4f-ii-R10,
R-EXPLAIN's precedent, R-11), and line 6's and line 20's Other words are capped on the box their
computed cell prints in (T4-OTHER, R-26).

Like the other schema tools it copies `field()`, `dumps()`, `_cap()` and `_narrowest()`
(`build_form_108.py`) rather than importing them: the tools folder isn't a package.
"""

import hashlib
import json
import math
import os
import re
import string
import sys
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INDEX_DIR = ROOT / "data" / "forms" / "field_index"
SCHEMAS_DIR = ROOT / "data" / "forms" / "schemas"
PDFS = ROOT / "data" / "forms" / "pdfs"
ADDENDUM = INDEX_DIR / "audit" / "step2_verification.json"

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
    # Lines 13-19 (OC §2.7, 4g-ii Task 3).
    # DRAFT: counsel C-41
    "l13_rows.description": "line 13's description of the gifts",
    # DRAFT: counsel C-41
    "l13_rows.name": "line 13's name of the person who got the gift",
    # DRAFT: counsel C-41
    "l13_rows.street": "line 13's street",
    # DRAFT: counsel C-41
    "l13_rows.street_2": "line 13's second street line",
    # DRAFT: counsel C-41
    "l13_rows.city": "line 13's city",
    # DRAFT: counsel C-41
    "l13_rows.relationship": "line 13's relationship to you",
    # DRAFT: counsel C-41
    "l14_rows.description": "line 14's description of what you contributed",
    # DRAFT: counsel C-41
    "l14_rows.name": "line 14's charity's name",
    # DRAFT: counsel C-41
    "l14_rows.street": "line 14's street",
    # DRAFT: counsel C-41
    "l14_rows.street_2": "line 14's second street line",
    # DRAFT: counsel C-41
    "l14_rows.city": "line 14's city",
    # DRAFT: counsel C-41
    "l15_rows.description": "line 15's description of the property and the loss",
    # DRAFT: counsel C-41
    "l15_rows.insurance": "line 15's description of the insurance coverage",
    # DRAFT: counsel C-41
    "l16_rows.name": "line 16's name of the person paid",
    # DRAFT: counsel C-41
    "l16_rows.street": "line 16's street",
    # DRAFT: counsel C-41
    "l16_rows.street_2": "line 16's second street line",
    # DRAFT: counsel C-41
    "l16_rows.city": "line 16's city",
    # DRAFT: counsel C-41
    "l16_rows.email": "line 16's email or website address",
    # DRAFT: counsel C-41
    "l16_rows.description": "line 16's description of the property transferred",
    # DRAFT: counsel C-41
    "l16_rows.payer": "line 16's person who made the payment",
    # DRAFT: counsel C-41
    "l17_rows.name": "line 17's name of the person paid",
    # DRAFT: counsel C-41
    "l17_rows.street": "line 17's street",
    # DRAFT: counsel C-41
    "l17_rows.street_2": "line 17's second street line",
    # DRAFT: counsel C-41
    "l17_rows.city": "line 17's city",
    # DRAFT: counsel C-41
    "l17_rows.description": "line 17's description of the property transferred",
    # DRAFT: counsel C-41
    "l18_rows.name": "line 18's name of the person who got the transfer",
    # DRAFT: counsel C-41
    "l18_rows.street": "line 18's street",
    # DRAFT: counsel C-41
    "l18_rows.street_2": "line 18's second street line",
    # DRAFT: counsel C-41
    "l18_rows.city": "line 18's city",
    # DRAFT: counsel C-41
    "l18_rows.relationship": "line 18's relationship to you",
    # DRAFT: counsel C-41
    "l18_rows.description": "line 18's description of the property",
    # DRAFT: counsel C-41
    "l18_rows.exchange": "line 18's property or payments received in exchange",
    # DRAFT: counsel C-41
    "l19_rows.trust": "line 19's name of the trust",
    # DRAFT: counsel C-41
    "l19_rows.description": "line 19's description of the property transferred",
    # Lines 20-24 (OC §2.7, 4g-ii Task 4).
    # DRAFT: counsel C-41
    "l20_rows.name": "line 20's name of the institution",
    # DRAFT: counsel C-41
    "l20_rows.street": "line 20's street",
    # DRAFT: counsel C-41
    "l20_rows.street_2": "line 20's second street line",
    # DRAFT: counsel C-41
    "l20_rows.city": "line 20's city",
    # DRAFT: counsel C-41
    "l20_rows.other_text": "line 20's other kind of account",
    # DRAFT: counsel C-41
    "l21_rows.name": "line 21's name of the institution",
    # DRAFT: counsel C-41
    "l21_rows.street": "line 21's street",
    # DRAFT: counsel C-41
    "l21_rows.street_2": "line 21's second street line",
    # DRAFT: counsel C-41
    "l21_rows.city": "line 21's city",
    # DRAFT: counsel C-41
    "l21_rows.access_name": "line 21's name of who else had access",
    # DRAFT: counsel C-41
    "l21_rows.access_street": "line 21's street for who else had access",
    # DRAFT: counsel C-41
    "l21_rows.access_city": "line 21's city for who else had access",
    # DRAFT: counsel C-41
    "l21_rows.contents": "line 21's description of the contents",
    # DRAFT: counsel C-41
    "l22_rows.name": "line 22's name of the storage facility",
    # DRAFT: counsel C-41
    "l22_rows.street": "line 22's street",
    # DRAFT: counsel C-41
    "l22_rows.street_2": "line 22's second street line",
    # DRAFT: counsel C-41
    "l22_rows.city": "line 22's city",
    # DRAFT: counsel C-41
    "l22_rows.access_name": "line 22's name of who else has access",
    # DRAFT: counsel C-41
    "l22_rows.access_street": "line 22's street for who else has access",
    # DRAFT: counsel C-41
    "l22_rows.access_city": "line 22's city for who else has access",
    # DRAFT: counsel C-41
    "l22_rows.contents": "line 22's description of the contents",
    # DRAFT: counsel C-41
    "l23_rows.name": "line 23's owner's name",
    # DRAFT: counsel C-41
    "l23_rows.street": "line 23's street",
    # DRAFT: counsel C-41
    "l23_rows.street_2": "line 23's second street line",
    # DRAFT: counsel C-41
    "l23_rows.city": "line 23's city",
    # DRAFT: counsel C-41
    "l23_rows.where_street": "line 23's street for where the property is",
    # DRAFT: counsel C-41
    "l23_rows.where_street_2": "line 23's second street line for where the property is",
    # DRAFT: counsel C-41
    "l23_rows.where_city": "line 23's city for where the property is",
    # DRAFT: counsel C-41
    "l23_rows.description": "line 23's description of the property",
    # DRAFT: counsel C-41
    "l24_rows.site_name": "line 24's name of the site",
    # DRAFT: counsel C-41
    "l24_rows.site_street": "line 24's street for the site",
    # DRAFT: counsel C-41
    "l24_rows.site_street_2": "line 24's second street line for the site",
    # DRAFT: counsel C-41
    "l24_rows.site_city": "line 24's city for the site",
    # DRAFT: counsel C-41
    "l24_rows.unit_name": "line 24's governmental unit",
    # DRAFT: counsel C-41
    "l24_rows.unit_street": "line 24's street for the governmental unit",
    # DRAFT: counsel C-41
    "l24_rows.unit_city": "line 24's city for the governmental unit",
    # DRAFT: counsel C-41
    "l24_rows.law": "line 24's environmental law",
    # Lines 25-28 (OC §2.7, 4g-ii Task 5).
    # DRAFT: counsel C-41
    "l25_rows.site_name": "line 25's name of the site",
    # DRAFT: counsel C-41
    "l25_rows.site_street": "line 25's street for the site",
    # DRAFT: counsel C-41
    "l25_rows.site_street_2": "line 25's second street line for the site",
    # DRAFT: counsel C-41
    "l25_rows.site_city": "line 25's city for the site",
    # DRAFT: counsel C-41
    "l25_rows.unit_name": "line 25's governmental unit",
    # DRAFT: counsel C-41
    "l25_rows.unit_street": "line 25's street for the governmental unit",
    # DRAFT: counsel C-41
    "l25_rows.unit_city": "line 25's city for the governmental unit",
    # DRAFT: counsel C-41
    "l25_rows.law": "line 25's environmental law",
    # DRAFT: counsel C-41
    "l26_rows.case_title": "line 26's case title",
    # DRAFT: counsel C-41
    "l26_rows.case_number": "line 26's case number",
    # DRAFT: counsel C-41
    "l26_rows.nature": "line 26's nature of the case",
    # DRAFT: counsel C-41
    "l26_rows.court_name": "line 26's court name",
    # DRAFT: counsel C-41
    "l26_rows.court_street": "line 26's court street",
    # DRAFT: counsel C-41
    "l26_rows.court_city": "line 26's court city",
    # DRAFT: counsel C-41
    "l27_rows.name": "line 27's business name",
    # DRAFT: counsel C-41
    "l27_rows.street": "line 27's street",
    # DRAFT: counsel C-41
    "l27_rows.street_2": "line 27's second street line",
    # DRAFT: counsel C-41
    "l27_rows.city": "line 27's city",
    # DRAFT: counsel C-41
    "l27_rows.nature": "line 27's nature of the business",
    # DRAFT: counsel C-41
    "l27_rows.accountant": "line 27's name of the accountant or bookkeeper",
    # DRAFT: counsel C-41
    "l28_rows.name": "line 28's name of who got the statement",
    # DRAFT: counsel C-41
    "l28_rows.street": "line 28's street",
    # DRAFT: counsel C-41
    "l28_rows.street_2": "line 28's second street line",
    # DRAFT: counsel C-41
    "l28_rows.city": "line 28's city",
}
# Line 9's case title prints across two boxes, so its cap is both boxes' (4f-ii-R10), and so does
# line 26's, split at its own first box (R-11).
CASE_TITLE_HALVES = ("affairs.l9_rows[].case_title_1", "affairs.l9_rows[].case_title_2")
L26_CASE_TITLE_HALVES = ("affairs.l26_rows[].case_title_1", "affairs.l26_rows[].case_title_2")
# So does line 19's trust's name, split at its own first box (R-11).
TRUST_HALVES = ("affairs.l19_rows[].trust_1", "affairs.l19_rows[].trust_2")
# Line 6's Other words print in their boxes only beside a ticked Other, through their own computed
# cell, so their cap is that cell's box's (T4-OTHER).
OTHER_WORDS = ("affairs.l6_rows[].other_words",)
# So do line 20's (R-26).
L20_OTHER_WORDS = ("affairs.l20_rows[].other_words",)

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
_KINDS = ("checking", "savings", "money_market", "brokerage", "other")
# The second address blocks' cells: lines 21 and 22's who-else block and line 24's governmental
# unit have one street box (D§3.3); line 23's where block and line 24's site have two.
_ACCESS = ("access_name", "access_street", "access_city", "access_state", "access_zip")
_WHERE = ("where_street", "where_street_2", "where_city", "where_state", "where_zip")
_SITE = ("site_name", "site_street", "site_street_2", "site_city", "site_state", "site_zip")
_UNIT = ("unit_name", "unit_street", "unit_city", "unit_state", "unit_zip")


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
                    "Was this payment for…", "l6_rows", "paid_for", 100, (*_PAID_FOR, "other_words")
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
                    "Case title", "l9_rows", "case_title", 100, ("case_title_1", "case_title_2")
                ),
                # A court's case number has no space to wrap at: 104 pt takes about 18 characters
                # at 10 pt, such as "2024-CH-0012345" (FR-L9-WIDTH)
                _column("Case number", "l9_rows", "case_number", 104),
                _column("Nature of the case", "l9_rows", "nature", 84),
                _column(AFFAIRS_SHEET_COLUMN_COURT, "l9_rows", "court", 112, _COURT),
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
    # Lines 13-19 (D§4.4): each column in the form's own words, the widths sized by a row of
    # ordinary values (R-35, Ruling 4gii-20).
    "f107_l13": {
        "number": "13.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=13),
            "line_width": 42,
            # The relationship holds a family word within its 16-character cap whole at 10 pt
            # plus 4 pt of padding (Ruling T3-REL): "Granddaughter" (67.3 pt) and
            # "Daughter-in-law" (70.6) in 76. Its 14 pt came from the description (130 to 116).
            "columns": [
                _column("Describe the gifts", "l13_rows", "description", 116),
                _column(
                    "Person to Whom You Gave the Gift",
                    "l13_rows",
                    "name_and_address",
                    150,
                    ("name", *_ADDRESS),
                ),
                _column("Person’s relationship to you", "l13_rows", "relationship", 76),
                _column("Dates you gave the gifts", "l13_rows", "dates", 60, ("date_1", "date_2")),
                _column("Value", "l13_rows", "values", 60, ("value_1", "value_2")),
            ],
        },
    },
    "f107_l14": {
        "number": "14.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=14),
            "line_width": 42,
            "columns": [
                _column("Describe what you contributed", "l14_rows", "description", 150),
                _column("Charity’s Name", "l14_rows", "name_and_address", 172, ("name", *_ADDRESS)),
                _column("Date you contributed", "l14_rows", "dates", 70, ("date_1", "date_2")),
                _column("Value", "l14_rows", "values", 70, ("value_1", "value_2")),
            ],
        },
    },
    "f107_l15": {
        "number": "15.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=15),
            "line_width": 42,
            "columns": [
                _column(
                    "Describe the property you lost and how the loss occurred",
                    "l15_rows",
                    "description",
                    160,
                ),
                _column(
                    "Describe any insurance coverage for the loss", "l15_rows", "insurance", 172
                ),
                _column("Date of your loss", "l15_rows", "date", 60),
                _column("Value of property lost", "l15_rows", "value", 70),
            ],
        },
    },
    "f107_l16": {
        "number": "16.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=16),
            "line_width": 42,
            # A word never wraps, so each column holds its widest ordinary word at 10 pt plus 4 pt
            # of padding (Ruling 4gii-20): the address "www.democounseling.example" (137.8 pt) in
            # 145; "Carpentersville," (69.5) in the name and address's 74; "representation"
            # (63.9) in the description's 68; a date (50.0) in 55; any amount up to 9999999.99
            # (52.8) in 57, as D's 58 took; "Grandmother" (58.9) in the payer's 63. The payer's
            # 9 pt and the description's 13 came from the email (FR-L16): a third payment from a
            # grandmother, or for a lawyer's representation, must not refuse the form.
            "columns": [
                _column(
                    "Person Who Was Paid", "l16_rows", "name_and_address", 74, ("name", *_ADDRESS)
                ),
                _column("Email or website address", "l16_rows", "email", 145),
                _column(
                    "Description and value of any property transferred",
                    "l16_rows",
                    "description",
                    68,
                ),
                _column(
                    "Date payment or transfer was made",
                    "l16_rows",
                    "dates",
                    55,
                    ("date_1", "date_2"),
                ),
                _column("Amount of payment", "l16_rows", "amounts", 57, ("amount_1", "amount_2")),
                _column("Person Who Made the Payment, if Not You", "l16_rows", "payer", 63),
            ],
        },
    },
    "f107_l17": {
        "number": "17.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=17),
            "line_width": 42,
            "columns": [
                _column(
                    "Person Who Was Paid", "l17_rows", "name_and_address", 150, ("name", *_ADDRESS)
                ),
                _column(
                    "Description and value of any property transferred",
                    "l17_rows",
                    "description",
                    150,
                ),
                _column(
                    "Date payment or transfer was made",
                    "l17_rows",
                    "dates",
                    80,
                    ("date_1", "date_2"),
                ),
                _column("Amount of payment", "l17_rows", "amounts", 82, ("amount_1", "amount_2")),
            ],
        },
    },
    "f107_l18": {
        "number": "18.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=18),
            "line_width": 42,
            # The relationship holds "Granddaughter" (67.3 pt) and "Daughter-in-law" (70.6) in 76,
            # as line 13's does (Ruling T3-REL). Its 14 pt came from the description and the
            # exchange (110 to 103 each).
            "columns": [
                _column(
                    "Person Who Received Transfer",
                    "l18_rows",
                    "name_and_address",
                    120,
                    ("name", *_ADDRESS),
                ),
                _column("Person’s relationship to you", "l18_rows", "relationship", 76),
                _column(
                    "Description and value of property transferred",
                    "l18_rows",
                    "description",
                    103,
                ),
                _column(
                    "Describe any property or payments received or debts paid in exchange",
                    "l18_rows",
                    "exchange",
                    103,
                ),
                _column("Date transfer was made", "l18_rows", "date", 60),
            ],
        },
    },
    "f107_l19": {
        "number": "19.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=19),
            "line_width": 42,
            "columns": [
                _column("Name of trust", "l19_rows", "trust", 140, ("trust_1", "trust_2")),
                _column(
                    "Description and value of the property transferred",
                    "l19_rows",
                    "description",
                    250,
                ),
                _column("Date transfer was made", "l19_rows", "date", 72),
            ],
        },
    },
    # Lines 20-24 (D§4.4, 4g-ii Task 4), sized as lines 13-19's (R-35, Ruling 4gii-20).
    "f107_l20": {
        "number": "20.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=20),
            "line_width": 42,
            "columns": [
                _column(
                    "Name of Financial Institution",
                    "l20_rows",
                    "name_and_address",
                    140,
                    ("name", *_ADDRESS),
                ),
                _column("Last 4 digits of account number", "l20_rows", "last_4", 60),
                _column(
                    "Type of account or instrument",
                    "l20_rows",
                    "kinds",
                    112,
                    (*_KINDS, "other_words"),
                ),
                _column(
                    "Date account was closed, sold, moved, or transferred", "l20_rows", "date", 80
                ),
                _column("Last balance before closing or transfer", "l20_rows", "balance", 70),
            ],
        },
    },
    **{
        f"f107_l{line}": {
            "number": f"{line}.{{n}}",
            "sheet": {
                "title": AFFAIRS_SHEET_TITLE.format(n=line),
                "line_width": 42,
                "columns": [
                    _column(
                        name_words, f"l{line}_rows", "name_and_address", 130, ("name", *_ADDRESS)
                    ),
                    _column(access_words, f"l{line}_rows", "access_name_and_address", 130, _ACCESS),
                    _column("Describe the contents", f"l{line}_rows", "contents", 150),
                    # The filer's own Yes or No, printed in the words beside its box (R-23).
                    _column("Do you still have it?", f"l{line}_rows", "still_have", 52),
                ],
            },
        }
        for line, name_words, access_words in (
            (21, "Name of Financial Institution", "Who else had access to it?"),
            (22, "Name of Storage Facility", "Who else has or had access to it?"),
        )
    },
    "f107_l23": {
        "number": "23.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=23),
            "line_width": 42,
            "columns": [
                _column("Owner’s Name", "l23_rows", "name_and_address", 130, ("name", *_ADDRESS)),
                _column("Where is the property?", "l23_rows", "where_address", 130, _WHERE),
                _column("Describe the property", "l23_rows", "description", 132),
                _column("Value", "l23_rows", "value", 70),
            ],
        },
    },
    # Lines 24 and 25 ask about the same site and unit, with the same columns (4g-ii Task 5).
    **{
        f"f107_l{line}": {
            "number": f"{line}.{{n}}",
            "sheet": {
                "title": AFFAIRS_SHEET_TITLE.format(n=line),
                "line_width": 42,
                "columns": [
                    _column("Name of site", f"l{line}_rows", "site_name_and_address", 140, _SITE),
                    _column(
                        "Governmental unit", f"l{line}_rows", "unit_name_and_address", 140, _UNIT
                    ),
                    _column("Environmental law, if you know it", f"l{line}_rows", "law", 122),
                    _column("Date of notice", f"l{line}_rows", "date", 60),
                ],
            },
        }
        for line in (24, 25)
    },
    # Lines 26-28 (D§4.4, 4g-ii Task 5). Line 26's sheet is line 9's, its line column widened for
    # "26.9999" and its nature narrowed to keep 462 (D§4.4), and its status column prints the
    # form's word through status_words, which covers the three status boxes: a covering column
    # prints its cell as it is, so the stored status would print as its key (PF-62, PF-64).
    "f107_l26": {
        "number": "26.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=26),
            "line_width": 42,
            "columns": [
                _column(
                    "Case title", "l26_rows", "case_title", 100, ("case_title_1", "case_title_2")
                ),
                _column("Case number", "l26_rows", "case_number", 104),
                _column("Nature of the case", "l26_rows", "nature", 78),
                _column(AFFAIRS_SHEET_COLUMN_COURT, "l26_rows", "court", 112, _COURT),
                _column(
                    "Status of the case",
                    "l26_rows",
                    "status_words",
                    68,
                    ("status_pending", "status_on_appeal", "status_concluded"),
                ),
            ],
        },
    },
    "f107_l27": {
        "number": "27.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=27),
            "line_width": 42,
            "columns": [
                _column("Business Name", "l27_rows", "name_and_address", 140, ("name", *_ADDRESS)),
                _column("Describe the nature of the business", "l27_rows", "nature", 120),
                _column("Employer Identification number", "l27_rows", "ein", 70),
                _column("Name of accountant or bookkeeper", "l27_rows", "accountant", 72),
                _column("Dates business existed", "l27_rows", "dates_existed", 60, ("from", "to")),
            ],
        },
    },
    "f107_l28": {
        "number": "28.{n}",
        "sheet": {
            "title": AFFAIRS_SHEET_TITLE.format(n=28),
            "line_width": 42,
            "columns": [
                _column("Name", "l28_rows", "name_and_address", 330, ("name", *_ADDRESS)),
                _column("Date issued", "l28_rows", "date", 132),
            ],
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
            "other_words": ("Other {row}", "Was this payment for…: Other, its words"),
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
    # Lines 13-19 (4g-ii Task 3), by name and rect from the index (Ruling 4gii-18). On every line
    # the upper street box takes `street` and the lower `street_2`, so an address reads top to
    # bottom (R-20); on lines 13 and 14 the page captions the lower box, Address2, "Number Street"
    # and leaves the upper, "address", uncaptioned.
    (
        "f107_l13",
        13,
        "l13_rows",
        "ab",
        {
            "description": ("Describe 13{row}", "Describe the gifts"),
            "name": ("Name to who you gave gift 13{row}", "Person to Whom You Gave the Gift"),
            "street": ("address 13{row}", "Number Street"),
            "street_2": ("Address2 13{row}", "Number Street, second line"),
            "city": ("City 13{row}", "City"),
            "state": ("State 13{row}", "State"),
            "zip": ("ZIP Code 13{row}", "ZIP Code"),
            "relationship": ("Relation 13{row}", "Person’s relationship to you"),
            "date_1": ("Date1 13{row}", "Dates you gave the gifts, first"),
            "date_2": ("Date2 13{row}", "Dates you gave the gifts, second"),
            "value_1": ("Amount1 13{row}", "Value, first"),
            "value_2": ("Amount2 13{row}", "Value, second"),
        },
    ),
    (
        "f107_l14",
        14,
        "l14_rows",
        "1",
        {
            "description": ("Describe 14", "Describe what you contributed"),
            "name": ("Charitys Name 14", "Charity’s Name"),
            "street": ("address 14", "Number Street"),
            "street_2": ("Address2 14", "Number Street, second line"),
            "city": ("City 14", "City"),
            "state": ("State 14", "State"),
            "zip": ("ZIP Code 14", "ZIP Code"),
            "date_1": ("Date1 14", "Date you contributed, first"),
            "date_2": ("Date2 14", "Date you contributed, second"),
            "value_1": ("Amount1 14", "Value, first"),
            "value_2": ("Amount2 14", "Value, second"),
        },
    ),
    (
        "f107_l15",
        15,
        "l15_rows",
        "1",
        {
            "description": (
                "Describe1 15",
                "Describe the property you lost and how the loss occurred",
            ),
            "insurance": ("Describe2 15", "Describe any insurance coverage for the loss"),
            "date": ("Date1 15", "Date of your loss"),
            "value": ("Amount1 15", "Value of property lost"),
        },
    ),
    (
        "f107_l16",
        16,
        "l16_rows",
        "ab",
        {
            "name": ("Name to who you was paid 16{row}", "Person Who Was Paid"),
            "street": ("address 16{row}", "Number Street"),
            "street_2": ("Address2 16{row}", "Number Street, second line"),
            "city": ("City 16{row}", "City"),
            "state": ("State 16{row}", "State"),
            "zip": ("ZIP Code 16{row}", "ZIP Code"),
            "email": ("Email 16{row}", "Email or website address"),
            "description": (
                "Describe 16{row}",
                "Description and value of any property transferred",
            ),
            "date_1": ("Date1 16{row}", "Date payment or transfer was made, first"),
            "date_2": ("Date2 16{row}", "Date payment or transfer was made, second"),
            "amount_1": ("Amount1 16{row}", "Amount of payment, first"),
            "amount_2": ("Amount2 16{row}", "Amount of payment, second"),
            "payer": ("Person who paid 16{row}", "Person Who Made the Payment, if Not You"),
        },
    ),
    (
        "f107_l17",
        17,
        "l17_rows",
        "1",
        {
            "name": ("Name to who you was paid 17", "Person Who Was Paid"),
            "street": ("address 17", "Number Street"),
            "street_2": ("Address2 17", "Number Street, second line"),
            "city": ("City 17", "City"),
            "state": ("State 17", "State"),
            "zip": ("ZIP Code 17", "ZIP Code"),
            "description": ("Describe 17", "Description and value of any property transferred"),
            "date_1": ("Date1 17", "Date payment or transfer was made, first"),
            "date_2": ("Date2 17", "Date payment or transfer was made, second"),
            "amount_1": ("Amount1 17", "Amount of payment, first"),
            "amount_2": ("Amount2 17", "Amount of payment, second"),
        },
    ),
    (
        "f107_l18",
        18,
        "l18_rows",
        "ab",
        {
            "name": ("Name to who you received transfer 18{row}", "Person Who Received Transfer"),
            "street": ("address 18{row}", "Number Street"),
            "street_2": ("Address2 18{row}", "Number Street, second line"),
            "city": ("City 18{row}", "City"),
            "state": ("State 18{row}", "State"),
            "zip": ("ZIP Code 18{row}", "ZIP Code"),
            "relationship": ("Relation 18{row}", "Person’s relationship to you"),
            "description": ("Describe1 18{row}", "Description and value of property transferred"),
            "exchange": (
                "Describe2 18{row}",
                "Describe any property or payments received or debts paid in exchange",
            ),
            "date": ("Date1 18{row}", "Date transfer was made"),
        },
    ),
    (
        "f107_l19",
        19,
        "l19_rows",
        "1",
        {
            "trust_1": ("Name of trust1 19", "Name of trust, first line"),
            "trust_2": ("Name of trust2 19", "Name of trust, second line"),
            "description": (
                "Describe 19",
                "Description and value of the property transferred",
            ),
            "date": ("Date1 18b", "Date transfer was made"),
        },
    ),
    # Lines 20-24 (4g-ii Task 4), by name and rect as lines 13-19's. Each kind box on line 20 ticks
    # in its own export state (R-22); lines 21 and 22's "Do you still have it?" is the filer's own
    # Yes or No (R-23). Each line's ZIP boxes are one name drawn twice, told apart by tag in
    # SLOT_BOXES (R-18).
    (
        "f107_l20",
        20,
        "l20_rows",
        "ab",
        {
            "name": ("Name of financial institution 20{row}", "Name of Financial Institution"),
            "street": ("address 20{row}", "Number Street"),
            "street_2": ("Address2 20{row}", "Number Street, second line"),
            "city": ("City 20{row}", "City"),
            "state": ("State 20{row}", "State"),
            "zip": ("ZIP Code 20a", "ZIP Code"),
            "last_4": ("account number 20{row}", "Last 4 digits of account number"),
            "checking": ("check Checking 20{row}", "Type of account or instrument: Checking"),
            "savings": ("check Savings 20{row}", "Type of account or instrument: Savings"),
            "money_market": (
                "check Money market 20{row}",
                "Type of account or instrument: Money market",
            ),
            "brokerage": ("check brokerage 20{row}", "Type of account or instrument: Brokerage"),
            "other": ("check other 20{row}", "Type of account or instrument: Other"),
            "other_words": ("Other 20{row}", "Type of account or instrument: Other, its words"),
            "date": (
                "Date closed 20{row}",
                "Date account was closed, sold, moved, or transferred",
            ),
            "balance": ("Balance 20{row}", "Last balance before closing or transfer"),
        },
    ),
    *(
        (
            f"f107_l{line}",
            line,
            f"l{line}_rows",
            "1",
            {
                "name": (f"Name of financial institution {line}a", name_words),
                "street": (f"address {line}a", "Number Street"),
                "street_2": (street_2, "Number Street, second line"),
                "city": (f"City {line}a", "City"),
                "state": (f"State {line}a", "State"),
                "zip": (f"ZIP Code {line}a", "ZIP Code"),
                "access_name": (f"Name of who else had access {line}b", f"{access_words}, Name"),
                "access_street": (f"address {line}b", f"{access_words}, Number Street"),
                "access_city": (f"City {line}b", f"{access_words}, City"),
                "access_state": (f"State {line}b", f"{access_words}, State"),
                "access_zip": (f"ZIP Code {line}a", f"{access_words}, ZIP Code"),
                "contents": (f"Describe {line}", "Describe the contents"),
                "still_have": (f"check{line}a", "Do you still have it?"),
            },
        )
        for line, name_words, street_2, access_words in (
            (21, "Name of Financial Institution", "Address2 21", "Who else had access to it?"),
            (22, "Name of Storage Facility", "Address2 22a", "Who else has or had access to it?"),
        )
    ),
    (
        "f107_l23",
        23,
        "l23_rows",
        "1",
        {
            "name": ("Name of owner 23a", "Owner’s Name"),
            "street": ("address 23a", "Number Street"),
            "street_2": ("Address2 23a", "Number Street, second line"),
            "city": ("City 23a", "City"),
            "state": ("State 23a", "State"),
            "zip": ("ZIP Code 23a", "ZIP Code"),
            "where_street": ("address 23b", "Where is the property?, Number Street"),
            "where_street_2": (
                "Address2 23b",
                "Where is the property?, Number Street, second line",
            ),
            "where_city": ("City 23b", "Where is the property?, City"),
            "where_state": ("State 23b", "Where is the property?, State"),
            "where_zip": ("ZIP Code 23b", "Where is the property?, ZIP Code"),
            "description": ("Describe 23", "Describe the property"),
            "value": ("Value 23b", "Value"),
        },
    ),
    # Line 25's boxes are line 24's, named with 25 (4g-ii Task 5).
    *(
        (
            f"f107_l{line}",
            line,
            f"l{line}_rows",
            "1",
            {
                "site_name": (f"Name of site {line}a", "Name of site"),
                "site_street": (f"address {line}a", "Number Street"),
                "site_street_2": (f"Address2 {line}a", "Number Street, second line"),
                "site_city": (f"City {line}a", "City"),
                "site_state": (f"State {line}a", "State"),
                "site_zip": (f"ZIP Code {line}a", "ZIP Code"),
                "unit_name": (f"Government unit {line}b", "Governmental unit"),
                # The unit's one street box is named Address2, the site's second line's name.
                "unit_street": (f"Address2 {line}b", "Governmental unit, Number Street"),
                "unit_city": (f"City {line}b", "Governmental unit, City"),
                "unit_state": (f"State {line}b", "Governmental unit, State"),
                "unit_zip": (f"ZIP Code {line}b", "Governmental unit, ZIP Code"),
                "law": (f"Describe {line}", "Environmental law, if you know it"),
                "date": (f"Date {line}", "Date of notice"),
            },
        )
        for line in (24, 25)
    ),
    # Lines 26-28 (4g-ii Task 5), by name and rect as lines 13-24's. Line 26's three status boxes
    # are widgets of check26, its Yes/No pair's name, each tagged in SLOT_BOXES and ticked by its
    # own computed cell (R-15); line 27's rows a and b are on page 11 and row c on page 12, whose
    # "To" box is a second widget of row b's name (R-18).
    (
        "f107_l26",
        26,
        "l26_rows",
        "1",
        {
            "case_title_1": ("Case title1 26", "Case title, first line"),
            "case_title_2": ("Case title2 26", "Case title, second line"),
            "case_number": ("Case number 26", "Case number"),
            "nature": ("Case nature 26", "Nature of the case"),
            "court_name": ("Court Name 26", "Court Name"),
            "court_street": ("Court address 26", "Court or agency, Number Street"),
            "court_city": ("Court City 26", "Court or agency, City"),
            "court_state": ("Court State 26", "Court or agency, State"),
            "court_zip": ("Court ZIP Code 26", "Court or agency, ZIP Code"),
            "status_pending": ("check26", "Status of the case: Pending"),
            "status_on_appeal": ("check26", "Status of the case: On appeal"),
            "status_concluded": ("check26", "Status of the case: Concluded"),
        },
    ),
    (
        "f107_l27",
        27,
        "l27_rows",
        "abc",
        {
            "name": ("Business Name 27{row}", "Business Name"),
            "street": ("address 27{row}", "Number Street"),
            "street_2": ("Address2 27{row}", "Number Street, second line"),
            "city": ("City 27{row}", "City"),
            "state": ("State 27{row}", "State"),
            "zip": ("ZIP Code 27{row}", "ZIP Code"),
            "nature": ("Describe nature 27{row}", "Describe the nature of the business"),
            "ein": (
                "Debtor1.Employer Identification Number27{row}",
                "Employer Identification number",
            ),
            "accountant": ("Accountant Name 27{row}", "Name of accountant or bookkeeper"),
            "from": ("Date from 27{row}", "Dates business existed: From"),
            "to": ("Date to 27a", "Dates business existed: To"),
        },
    ),
    (
        "f107_l28",
        28,
        "l28_rows",
        "1",
        {
            "name": ("Name 28", "Name"),
            "street": ("address 28", "Number Street"),
            "street_2": ("Address2 28", "Number Street, second line"),
            "city": ("City 28", "City"),
            "state": ("State 28", "State"),
            "zip": ("ZIP Code 28", "ZIP Code"),
            "date": ("Date 28", "Date issued"),
        },
    ),
]
# Row b's ZIP box is one name drawn on line 7 and again on line 8 (P9, R-10), line 18 row b's
# date box one name drawn again as line 19's date, and each of lines 20, 21 and 22's ZIP boxes one
# name drawn twice, line 20's in rows a and b, lines 21 and 22's in each row's two address blocks
# (R-18), and so on for lines 26 and 27: (group, row, cell) → (the name, its widget's tag).
SLOT_BOXES = {
    ("f107_l7", 2, "zip"): ("Insiders ZIP Code 7b", "T28"),
    ("f107_l8", 2, "zip"): ("Insiders ZIP Code 7b", "T54"),
    ("f107_l18", 2, "date"): ("Date1 18b", "T44"),
    ("f107_l19", 1, "date"): ("Date1 18b", "T6"),
    ("f107_l20", 1, "zip"): ("ZIP Code 20a", "T23"),
    ("f107_l20", 2, "zip"): ("ZIP Code 20a", "T40"),
    ("f107_l21", 1, "zip"): ("ZIP Code 21a", "T56"),
    ("f107_l21", 1, "access_zip"): ("ZIP Code 21a", "T53"),
    ("f107_l22", 1, "zip"): ("ZIP Code 22a", "T18"),
    ("f107_l22", 1, "access_zip"): ("ZIP Code 22a", "T15"),
    # Line 26's three status boxes, widgets of its Yes/No pair's name (R-15), and line 27 rows b
    # and c's "To" boxes, one name drawn on page 11 and again on page 12 (R-18).
    ("f107_l26", 1, "status_pending"): ("check26", "T23"),
    ("f107_l26", 1, "status_on_appeal"): ("check26", "T25"),
    ("f107_l26", 1, "status_concluded"): ("check26", "T27"),
    ("f107_l27", 2, "to"): ("Date to 27b", "T57"),
    ("f107_l27", 3, "to"): ("Date to 27b", "T13"),
}
# Line 27's five connection boxes, in the form's order, each with the key of the words the form
# prints beside it (R-19, R2-4); each box's state comes from the index, two of the five "no".
CONNECTION_BOXES = (
    ("check Sole Proprietor 27", "l27_sole_proprietor"),
    ("check LLC 27", "l27_llc"),
    ("check Partner 27", "l27_partner"),
    ("check Executive 27", "l27_officer"),
    ("check CorpOwner 27", "l27_owner"),
)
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

# Page 12's four boxes, byte for byte as the carried file held them (R-2, R2-12): the two
# signature lines (wet ink, unbound) and the paid-help pair. They are no placement: they stay out
# of `_placed`, `_crops` and `SEEN`.
PAGE_12_KEPT = [
    {
        "pdf_field": "Signature of Debtor 1",
        "type": "text",
        "source": "signature",
        "page": 12,
        "label": "Signature of Debtor 1",
        "required": False,
        "conditional_on": None,
        "value": None,
        "rule": None,
        "ingest_key": None,
        "binding": None,
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    },
    {
        "pdf_field": "Date signed Debtor 1",
        "type": "text",
        "source": "signature",
        "page": 12,
        "label": "Date signed by Debtor 1",
        "required": False,
        "conditional_on": None,
        "value": None,
        "rule": None,
        "ingest_key": None,
        "binding": None,
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    },
    {
        "pdf_field": "check30",
        "type": "checkbox",
        "source": "asked",
        "choices": {"yes": "/yes", "no": "/no"},
        "page": 12,
        "label": (
            "Did you pay or agree to pay someone who is not an attorney to help you fill out"
            " bankruptcy forms?"
        ),
        "required": False,
        "conditional_on": None,
        "value": None,
        "rule": None,
        "ingest_key": None,
        "binding": "petition.paid_preparer",
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    },
    {
        "pdf_field": "Name of person agreed to pay",
        "type": "text",
        "source": "asked",
        "page": 12,
        "label": "Name of person to help fill out forms (not an attorney)",
        "required": False,
        "conditional_on": "petition_paid_preparer_yes",
        "value": None,
        "rule": None,
        "ingest_key": None,
        "binding": "petition.preparer_name",
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    },
]

# The rows written before 4f-ii, re-emitted as they were: the header's name, which PAGE_12_KEPT
# keeps. Page 12's paid-help pair reads Review's answers (4i-i) and carries the 4i-i evidence.
# Line 6's check6 pair (4d) is image-checked with lines 1-12, its basis in BASIS.
KEPT_EVIDENCE = {
    ("check30", "asked:petition.paid_preparer"): (
        "Field index: check30 p12 'Did you pay or agree to pay someone who is not an attorney to"
        " help you fill out bankruptcy forms?', states /no ('No') and /yes ('Yes.'), "
        "adjudicated. Spec S:393 (4i-i): the filer answers Form 101's paid-preparer question "
        "once, on Review, in PetitionAnswers.paid_preparer, which prints on Form 101 (No_10, "
        "Yes Name of Person), 106Dec check1 and 107 check30."
    ),
    ("Name of person agreed to pay", "asked:petition.preparer_name"): (
        "Field index: Name of person agreed to pay p12 'Yes. Name of person (attach Official "
        "Form 119)' (tooltip 'Name of person to help fill out forms (not an attorney)'), "
        "adjudicated. Spec S:393 (4i-i): the filer names the person once, on Review, in "
        "PetitionAnswers.preparer_name, which prints on the three name boxes (101 "
        "undefined_22, 106Dec, 107) only under the Yes (petition_paid_preparer_yes)."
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
    "affairs_line_26_no": (
        "Ticks line 26's No only for the filer's own No (R-15); the box is a widget of check26, "
        "tagged apart from its Yes and its three status boxes"
    ),
    "affairs.l26_answer": (
        "Ticks line 26's Yes only for the filer's own Yes, a single box as line 5's is (R-15); the "
        "box is a widget of check26, tagged apart from its No and its three status boxes"
    ),
    **dict.fromkeys(
        (f"affairs.{key}" for _, key in CONNECTION_BOXES),
        "Ticks the box the form prints this connection's words beside, in its own state, only for "
        "the filer's own tick and only under line 27's Yes (affairs_l27_rows; R-19, R2-4), so no "
        "tick prints beside its No",
    ),
    "affairs_l6_consumer_answer": (
        "Prints line 6's answer in the $600 question's boxes only while Form 101 line 16 is "
        "consumer and the answer was given under that question (R-5)"
    ),
    "affairs_l6_other_answer": (
        "Prints line 6's answer in the $8,575 question's boxes only while Form 101 line 16 is "
        "business or neither and the answer was given under that question (R-5)"
    ),
    "debt_nature_consumer": (
        "Bound @3:T6, marked for legal review, its rule in ANSWER_BOX_RULES: the box prints Form "
        "101 line 16's answer (debt_nature; step 4 spec §5.3, S:176), only for the filer's own "
        "`consumer`. Ruling R-D6 and 4d-R7: the name is drawn twice, each widget its own box, so "
        "each answer has its own tagged binding through the line 16a rules' aliases; an "
        "unanswered line 16 ticks neither"
    ),
    "debt_nature_not_consumer": (
        "Bound @3:T3, not marked for legal review: the box prints Form 101 line 16's answer "
        "(debt_nature; step 4 spec §5.3, S:176), for `business` or `neither`. Ruling R-D6 and "
        "4d-R7: the name is drawn twice, each widget its own box, so each answer has its own "
        "tagged binding through the line 16a rules' aliases; an unanswered line 16 ticks neither"
    ),
    "answer": "Prints the filer's own answer: neither box while unanswered (S:773)",
}

# The bindings on every page's header, outside lines 1-12 and so outside the image check.
HEADER_RULES = ("full_name", "district_name")
# Page 12's "Did you attach additional pages to Your Statement of Financial Affairs…?" (P6).
ATTACHED_PAGES_BOX = "check29"

# The image check (R-19): (page, tag) → the words printed beside the widget, as the builder read
# them off its crop from `render`, never copied from the index; "unreadable" where it couldn't.
SEEN = {
    # Page 1: lines 1-3.
    (1, "T6"): "Married",
    (1, "T7"): "Not married",
    (1, "T8"): "No",
    (1, "T9"): "Yes. List all of the places you lived in the last 3 years.",
    (1, "T12"): "Number Street",
    (1, "T13"): "From",
    (1, "T16"): "To",
    (1, "T18"): "no words of its own: the second line under 'Number Street'",
    (1, "T20"): "City",
    (1, "T21"): "State",
    (1, "T22"): "ZIP Code",
    (1, "T28"): "Number Street",
    (1, "T29"): "From",
    (1, "T32"): "To",
    (1, "T34"): "no words of its own: the second line under 'Number Street'",
    (1, "T36"): "City",
    (1, "T37"): "State",
    (1, "T38"): "ZIP Code",
    (1, "T42"): "No",
    (1, "T43"): "Yes. Make sure you fill out Schedule H: Your Codebtors",
    # Page 2: lines 4 and 5.
    (2, "T3"): "No",
    (2, "T4"): "Yes. Fill in the details.",
    (2, "T5"): "Wages, commissions,",
    (2, "T7"): (
        "$, under Gross income (before deductions and exclusions), in the row From January 1 of "
        "current year until the date you filed for bankruptcy:"
    ),
    (2, "T9"): "Operating a business",
    (2, "T11"): "Wages, commissions,",
    (2, "T13"): "$, in the row For last calendar year: (January 1 to December 31, YYYY)",
    (2, "T15"): (
        "For last calendar year: (January 1 to December 31, YYYY), line 4's Wages and Operating "
        "boxes to its right"
    ),
    (2, "T16"): "Operating a business",
    (2, "T18"): "Wages, commissions,",
    (2, "T20"): "$, in the row For the calendar year before that:",
    (2, "T22"): (
        "For the calendar year before that: (January 1 to December 31, YYYY), line 4's Wages and "
        "Operating boxes to its right"
    ),
    (2, "T23"): "Operating a business",
    (2, "T25"): "No",
    (2, "T26"): "Yes. Fill in the details.",
    (2, "T27"): (
        "the first source line beside From January 1 of current year until the date you filed "
        "for bankruptcy:"
    ),
    (2, "T28"): "$, under (before deductions and exclusions), beside the first source line",
    (2, "T31"): "the second source line beside From January 1 of current year until the date you",
    (2, "T32"): "$, beside the current year's second source line",
    (2, "T35"): "the third source line beside the date you filed for bankruptcy:",
    (2, "T36"): "$, beside the current year's third source line",
    (2, "T39"): "the first source line beside For last calendar year:",
    (2, "T40"): "$, beside the last calendar year's first source line",
    (2, "T43"): "the second source line beside For last calendar year:",
    (2, "T44"): "$, beside the last calendar year's second source line",
    (2, "T47"): (
        "For last calendar year: (January 1 to December 31, YYYY), line 5's source lines to its "
        "right"
    ),
    (2, "T48"): "the third source line beside For last calendar year:",
    (2, "T49"): "$, beside the last calendar year's third source line",
    (2, "T52"): "the first source line beside For the calendar year before that:",
    (2, "T53"): "$, beside the calendar year before that's first source line",
    (2, "T56"): (
        "For the calendar year before that: (January 1 to December 31, YYYY), line 5's source "
        "lines to its right"
    ),
    (2, "T57"): "the second source line beside For the calendar year before that:",
    (2, "T58"): "$, beside the calendar year before that's second source line",
    (2, "T61"): "the third source line beside For the calendar year before that:",
    (2, "T62"): "$, beside the calendar year before that's third source line",
    # Page 3: line 6.
    (3, "T3"): "No. Neither Debtor 1 nor Debtor 2 has primarily con[sumer debts]",
    (3, "T4"): "No. Go to line 7.",
    (3, "T5"): "Yes. List below each creditor to whom you paid a total of $8,575* or more",
    (3, "T6"): "Yes. Debtor 1 or Debtor 2 or both have primarily con[sumer debts]",
    (3, "T7"): "No. Go to line 7.",
    (3, "T8"): "Yes. List below each creditor to whom you paid a total of $600 or more",
    (3, "T9"): "Creditor’s Name",
    (3, "T10"): "the first line under Dates of payment",
    (3, "T11"): "$, under Total amount paid",
    (3, "T12"): "$, under Amount you still owe",
    (3, "T13"): "Mortgage",
    (3, "T14"): "Car",
    (3, "T15"): "Number Street",
    (3, "T16"): "the second line under Dates of payment",
    (3, "T17"): "Credit card",
    (3, "T18"): "Loan repayment",
    (3, "T19"): "no words of its own: the second line under 'Number Street'",
    (3, "T20"): "the third line under Dates of payment",
    (3, "T21"): "Suppliers or vendors",
    (3, "T22"): "City",
    (3, "T23"): "State",
    (3, "T24"): "ZIP Code",
    (3, "T25"): "Other, the line after it",
    (3, "T26"): "Other",
    (3, "T27"): "Creditor’s Name",
    (3, "T28"): "the first line under Dates of payment, the second creditor's row",
    (3, "T29"): "$, under Total amount paid, the second creditor's row",
    (3, "T30"): "$, under Amount you still owe, the second creditor's row",
    (3, "T31"): "Mortgage",
    (3, "T32"): "Car",
    (3, "T33"): "Number Street",
    (3, "T34"): "the second line under Dates of payment, the second creditor's row",
    (3, "T35"): "Credit card",
    (3, "T36"): "Loan repayment",
    (3, "T37"): "no words of its own: the second line under 'Number Street'",
    (3, "T38"): "the third line under Dates of payment, the second creditor's row",
    (3, "T39"): "Suppliers or vendors",
    (3, "T40"): "City",
    (3, "T41"): "State",
    (3, "T42"): "ZIP Code",
    (3, "T43"): "Other",
    (3, "T44"): "Other, the line after it",
    (3, "T45"): "Creditor’s Name",
    (3, "T46"): "the first line under Dates of payment, the third creditor's row",
    (3, "T47"): "$, under Total amount paid, the third creditor's row",
    (3, "T48"): "$, under Amount you still owe, the third creditor's row",
    (3, "T49"): "Mortgage",
    (3, "T50"): "Car",
    (3, "T51"): "Number Street",
    (3, "T52"): "the second line under Dates of payment, the third creditor's row",
    (3, "T53"): "Credit card",
    (3, "T54"): "Loan repayment",
    (3, "T55"): "no words of its own: the second line under 'Number Street'",
    (3, "T56"): "the third line under Dates of payment, the third creditor's row",
    (3, "T57"): "Suppliers or vendors",
    (3, "T58"): "City",
    (3, "T59"): "State",
    (3, "T60"): "ZIP Code",
    (3, "T61"): "Other, the line after it",
    (3, "T62"): "Other",
    # Page 4: lines 7 and 8.
    (4, "T3"): "No",
    (4, "T4"): "Yes. List all payments to an insider.",
    (4, "T5"): "the box under Reason for this payment, the first insider's row",
    (4, "T6"): "Insider’s Name",
    (4, "T7"): "the first line under Dates of payment",
    (4, "T8"): "$, under Total amount paid",
    (4, "T9"): "$, under Amount you still owe",
    (4, "T10"): "Number Street",
    (4, "T11"): "the second line under Dates of payment",
    (4, "T12"): "no words of its own: the second line under 'Number Street'",
    (4, "T13"): "the third line under Dates of payment",
    (4, "T14"): "City",
    (4, "T15"): "State",
    (4, "T16"): "ZIP Code",
    (4, "T17"): "the box under Reason for this payment, the second insider's row",
    (4, "T18"): "Insider’s Name",
    (4, "T19"): "the first line under Dates of payment, the second insider's row",
    (4, "T20"): "$, under Total amount paid, the second insider's row",
    (4, "T21"): "$, under Amount you still owe, the second insider's row",
    (4, "T22"): "Number Street",
    (4, "T23"): "the second line under Dates of payment, the second insider's row",
    (4, "T24"): "no words of its own: the second line under 'Number Street'",
    (4, "T25"): "the third line under Dates of payment, the second insider's row",
    (4, "T26"): "City",
    (4, "T27"): "State",
    (4, "T28"): "ZIP Code",
    (4, "T29"): "No",
    (4, "T30"): "Yes. List all payments that benefited an insider.",
    (4, "T31"): (
        "the box under Reason for this payment / Include creditor’s name, the first insider's row"
    ),
    (4, "T32"): "Insider’s Name",
    (4, "T33"): "the first line under Dates of payment",
    (4, "T34"): "$, under Total amount paid",
    (4, "T35"): "$, under Amount you still owe",
    (4, "T36"): "Number Street",
    (4, "T37"): "the second line under Dates of payment",
    (4, "T38"): "no words of its own: the second line under 'Number Street'",
    (4, "T39"): "the third line under Dates of payment",
    (4, "T40"): "City",
    (4, "T41"): "State",
    (4, "T42"): "ZIP Code",
    (4, "T43"): (
        "the box under Reason for this payment / Include creditor’s name, the second insider's row"
    ),
    (4, "T44"): "Insider’s Name",
    (4, "T45"): "the first line under Dates of payment, the second insider's row",
    (4, "T46"): "$, under Total amount paid, the second insider's row",
    (4, "T47"): "$, under Amount you still owe, the second insider's row",
    (4, "T48"): "Number Street",
    (4, "T49"): "the second line under Dates of payment, the second insider's row",
    (4, "T50"): "no words of its own: the second line under 'Number Street'",
    (4, "T51"): "the third line under Dates of payment, the second insider's row",
    (4, "T52"): "City",
    (4, "T53"): "State",
    (4, "T54"): "ZIP Code",
    # Page 5: lines 9 and 10.
    (5, "T3"): "No",
    (5, "T4"): "Yes. Fill in the details.",
    (5, "T5"): "the box under Nature of the case, the first case's row",
    (5, "T6"): "Court Name",
    (5, "T7"): "Case title",
    (5, "T8"): "Pending",
    (5, "T9"): "On appeal",
    (5, "T10"): "no words of its own: the second line under 'Case title'",
    (5, "T11"): "Number Street",
    (5, "T12"): "Concluded",
    (5, "T13"): "Case number",
    (5, "T14"): "City",
    (5, "T15"): "State",
    (5, "T16"): "ZIP Code",
    (5, "T17"): "the box under Nature of the case, the second case's row",
    (5, "T18"): "Court Name",
    (5, "T19"): "Case title",
    (5, "T20"): "Pending",
    (5, "T21"): "On appeal",
    (5, "T22"): "no words of its own: the second line under 'Case title'",
    (5, "T23"): "Number Street",
    (5, "T24"): "Concluded",
    (5, "T25"): "Case number",
    (5, "T26"): "City",
    (5, "T27"): "State",
    (5, "T28"): "ZIP Code",
    (5, "T29"): "No. Go to line 11.",
    (5, "T30"): "Yes. Fill in the information below.",
    (5, "T31"): "the box under Describe the property, the first creditor's row",
    (5, "T32"): "Creditor’s Name",
    (5, "T33"): "the line under Date",
    (5, "T34"): "$, under Value of the property",
    (5, "T35"): "Number Street",
    (5, "T36"): "Property was repossessed.",
    (5, "T37"): "no words of its own: the line under the street line",
    (5, "T38"): "Property was foreclosed.",
    (5, "T39"): "Property was garnished.",
    (5, "T40"): "City",
    (5, "T41"): "State",
    (5, "T42"): "ZIP Code",
    (5, "T43"): "Property was attached, seized, or levied.",
    (5, "T44"): "the box under Describe the property, the second creditor's row",
    (5, "T45"): "the line under Date, the second creditor's row",
    (5, "T46"): "$, under Value of the property, the second creditor's row",
    (5, "T47"): "Creditor’s Name",
    (5, "T48"): "Number Street",
    (5, "T49"): "no words of its own: the line under the street line",
    (5, "T50"): "Property was repossessed.",
    (5, "T51"): "Property was foreclosed.",
    (5, "T52"): "City",
    (5, "T53"): "State",
    (5, "T54"): "ZIP Code",
    (5, "T55"): "Property was garnished.",
    (5, "T56"): "Property was attached, seized, or levied.",
    # Page 6: lines 11 and 12.
    (6, "T3"): "No",
    (6, "T4"): "Yes. Fill in the details.",
    (6, "T5"): "Creditor’s Name",
    (6, "T6"): "the box under Describe the action the creditor took",
    (6, "T7"): "Number Street",
    (6, "T8"): "the line under Date action was taken",
    (6, "T9"): "$, under Amount (the heading's lower half in the crop)",
    (6, "T10"): "no words of its own: the second line under 'Number Street'",
    (6, "T11"): "City",
    (6, "T12"): "State",
    (6, "T13"): "ZIP Code",
    (6, "T14"): "Last 4 digits of account number: XXXX–",
    (6, "T15"): "No",
    (6, "T16"): "Yes",
    # Page 6: line 13 (4g-ii Task 3).
    (6, "T17"): "No",
    (6, "T18"): "Yes. Fill in the details for each gift.",
    (6, "T19"): "the box under Describe the gifts, the first gift's row",
    (6, "T20"): "Person to Whom You Gave the Gift",
    (6, "T21"): "the first line under Dates you gave the gifts",
    (6, "T22"): "$, under Value",
    (6, "T23"): (
        "no words of its own: the line under 'Person to Whom You Gave the Gift', above the line "
        "captioned 'Number Street'"
    ),
    (6, "T24"): "the second line under Dates you gave the gifts",
    (6, "T25"): "$, the second line under Value",
    (6, "T26"): "Number Street",
    (6, "T27"): "City",
    (6, "T28"): "State",
    (6, "T29"): "ZIP Code",
    (6, "T30"): "Person’s relationship to you",
    (6, "T31"): "the box under Describe the gifts, the second gift's row",
    (6, "T32"): "Person to Whom You Gave the Gift, the second gift's row",
    (6, "T33"): "the first line under Dates you gave the gifts, the second gift's row",
    (6, "T34"): "$, under Value, the second gift's row",
    (6, "T35"): (
        "no words of its own: the line under 'Person to Whom You Gave the Gift', above the line "
        "captioned 'Number Street', the second gift's row"
    ),
    (6, "T36"): "the second line under Dates you gave the gifts, the second gift's row",
    (6, "T37"): "$, the second line under Value, the second gift's row",
    (6, "T38"): "Number Street, the second gift's row",
    (6, "T39"): "City, the second gift's row",
    (6, "T40"): "State, the second gift's row",
    (6, "T41"): "ZIP Code, the second gift's row",
    (6, "T42"): "Person’s relationship to you, the second gift's row",
    # Page 7: lines 14 and 15.
    (7, "T3"): "No",
    (7, "T4"): "Yes. Fill in the details for each gift or contribution.",
    (7, "T5"): "the box under Describe what you contributed",
    (7, "T6"): "Charity’s Name",
    (7, "T7"): "the first line under Date you contributed",
    (7, "T8"): "$, under Value",
    (7, "T9"): (
        "no words of its own: the line under 'Charity’s Name', above the line captioned "
        "'Number Street'"
    ),
    (7, "T10"): "the second line under Date you contributed",
    (7, "T11"): "$, the second line under Value",
    (7, "T12"): "Number Street",
    (7, "T13"): (
        "City (the page prints City, State and ZIP Code close together under this box's left "
        "part)"
    ),
    (7, "T14"): (
        "the box between the city box and the ZIP box on the one address line; the page prints "
        "'ZIP Code' starting just left of it, its captions bunched left of the boxes"
    ),
    (7, "T15"): (
        "the rightmost box on the address line, right of every caption ('ZIP Code' ends under the "
        "box to its left)"
    ),
    (7, "T16"): "No",
    (7, "T17"): "Yes. Fill in the details.",
    (7, "T18"): "the box under Describe the property you lost and how the loss occurred",
    (7, "T19"): "the box under Describe any insurance coverage for the loss",
    (7, "T20"): "the line under Date of your loss",
    (7, "T21"): "$, under Value of property lost",
    # Page 7: line 16, the first payment's row.
    (7, "T22"): "No",
    (7, "T23"): "Yes. Fill in the details.",
    (7, "T24"): "Person Who Was Paid",
    (7, "T25"): "the box under Description and value of any property transferred",
    (7, "T26"): "Number Street",
    (7, "T27"): "the first line under Date payment or transfer was made",
    (7, "T28"): "$, under Amount of payment",
    (7, "T29"): "no words of its own: the second line under 'Number Street'",
    (7, "T30"): "the second line under Date payment or transfer was made",
    (7, "T31"): "$, the second line under Amount of payment",
    (7, "T32"): "City",
    (7, "T33"): "State",
    (7, "T34"): "ZIP Code",
    (7, "T35"): "Email or website address",
    (7, "T36"): (
        "Person Who Made the Payment, if Not You (the box's top edge runs over the 'Email or "
        "website address' caption above it)"
    ),
    # Page 8: line 16, the second payment's row, under the headings page 8 prints again.
    (8, "T3"): "Person Who Was Paid",
    (8, "T4"): "the box under Description and value of any property transferred, top of page 8",
    (8, "T5"): "the first line under Date payment or transfer was made, top of page 8",
    (8, "T6"): "$, under Amount of payment, top of page 8",
    (8, "T7"): "Number Street",
    (8, "T8"): "the second line under Date payment or transfer was made, top of page 8",
    (8, "T9"): "$, the second line under Amount of payment, top of page 8",
    (8, "T10"): "no words of its own: the second line under 'Number Street'",
    (8, "T11"): "City",
    (8, "T12"): "State",
    (8, "T13"): "ZIP Code",
    (8, "T14"): "Email or website address",
    (8, "T15"): "Person Who Made the Payment, if Not You",
    # Page 8: line 17.
    (8, "T16"): "No",
    (8, "T17"): "Yes. Fill in the details.",
    (8, "T18"): "Person Who Was Paid",
    (8, "T19"): "the box under Description and value of any property transferred",
    (8, "T20"): "Number Street",
    (8, "T21"): "the first line under Date payment or transfer was made",
    (8, "T22"): "$, under Amount of payment",
    (8, "T23"): "no words of its own: the second line under 'Number Street'",
    (8, "T24"): "the second line under Date payment or transfer was made",
    (8, "T25"): "$, the second line under Amount of payment",
    (8, "T26"): "City",
    (8, "T27"): "State",
    (8, "T28"): "ZIP Code",
    # Page 8: line 18.
    (8, "T29"): "No",
    (8, "T30"): "Yes. Fill in the details.",
    (8, "T31"): "Person Who Received Transfer",
    (8, "T32"): "the box under Description and value of property transferred",
    (8, "T33"): (
        "the box under Describe any property or payments received or debts paid in exchange"
    ),
    (8, "T34"): "Number Street",
    (8, "T35"): "the line under Date transfer was made",
    (8, "T36"): "no words of its own: the second line under 'Number Street'",
    (8, "T37"): "City",
    (8, "T38"): "State",
    (8, "T39"): "ZIP Code",
    (8, "T40"): "Person’s relationship to you (the box's left edge runs over 'you')",
    (8, "T41"): "Person Who Received Transfer, the second transfer's row",
    (8, "T42"): (
        "the box under Description and value of property transferred, the second transfer's row "
        "(the heading prints above the first row alone)"
    ),
    (8, "T43"): (
        "the box under Describe any property or payments received or debts paid in exchange, the "
        "second transfer's row (the heading prints above the first row alone)"
    ),
    (8, "T44"): (
        "the line under Date transfer was made, the second transfer's row (the heading prints "
        "above the first row alone); the name's other widget is line 19's date, page 9"
    ),
    (8, "T45"): "Number Street, the second transfer's row",
    (8, "T46"): (
        "no words of its own: the second line under 'Number Street', the second transfer's row"
    ),
    (8, "T47"): "City, the second transfer's row",
    (8, "T48"): "State, the second transfer's row",
    (8, "T49"): "ZIP Code, the second transfer's row",
    (8, "T50"): "Person’s relationship to you, the second transfer's row",
    # Page 9: line 19.
    (9, "T3"): "No",
    (9, "T4"): "Yes. Fill in the details.",
    (9, "T5"): "the box under Description and value of the property transferred",
    (9, "T6"): (
        "the line under Date transfer was made, line 19's row; the name's other widget is line "
        "18's second row, page 8"
    ),
    (9, "T7"): "Name of trust",
    (9, "T8"): "no words of its own: the second line under 'Name of trust'",
    # Page 9: line 20, the first account's row (4g-ii Task 4).
    (9, "T9"): "No",
    (9, "T10"): "Yes. Fill in the details.",
    (9, "T11"): "Name of Financial Institution",
    (9, "T12"): "XXXX–, under Last 4 digits of account number",
    (9, "T13"): "Checking",
    (9, "T14"): "the line under Date account was closed, sold, moved, or transferred",
    (9, "T15"): "$, under Last balance before closing or transfer",
    (9, "T16"): "Number Street",
    (9, "T17"): "Savings",
    (9, "T18"): "no words of its own: the second line under 'Number Street'",
    (9, "T19"): "Money market",
    (9, "T20"): "Brokerage",
    (9, "T21"): "City",
    (9, "T22"): "State",
    (9, "T23"): "ZIP Code; the name's other widget is the second account's ZIP box",
    (9, "T24"): "Other",
    (9, "T25"): "the line beside Other, under Type of account or instrument",
    # Page 9: line 20, the second account's row, under the headings printed above the first.
    (9, "T26"): "Name of Financial Institution, the second account's row",
    (9, "T27"): (
        "XXXX–, under Last 4 digits of account number, the second account's row (the heading "
        "prints above the first row alone)"
    ),
    (9, "T28"): "Checking, the second account's row",
    (9, "T29"): (
        "the line under Date account was closed, sold, moved, or transferred, the second "
        "account's row (the heading prints above the first row alone)"
    ),
    (9, "T30"): (
        "$, under Last balance before closing or transfer, the second account's row (the heading "
        "prints above the first row alone)"
    ),
    (9, "T31"): "Savings, the second account's row",
    (9, "T32"): "Number Street, the second account's row",
    (9, "T33"): "Money market, the second account's row",
    (9, "T34"): (
        "no words of its own: the second line under 'Number Street', the second account's row"
    ),
    (9, "T35"): "Brokerage, the second account's row",
    (9, "T36"): "Other, the second account's row",
    (9, "T37"): "the line beside Other, the second account's row",
    (9, "T38"): "City, the second account's row",
    (9, "T39"): "State, the second account's row",
    (9, "T40"): (
        "ZIP Code, the second account's row; the name's other widget is the first account's ZIP "
        "box"
    ),
    # Page 9: line 21, the institution's block on the left, who else had access in the middle.
    (9, "T41"): "No",
    (9, "T42"): "Yes. Fill in the details.",
    (9, "T43"): "the box under Describe the contents",
    (9, "T44"): "No, under Do you still have it?",
    (9, "T45"): "Name of Financial Institution",
    (9, "T46"): "Name, under Who else had access to it?",
    (9, "T47"): "Yes, under Do you still have it?",
    (9, "T48"): "Number Street",
    (9, "T49"): "Number Street, under Who else had access to it?'s Name",
    (9, "T50"): "no words of its own: the second line under 'Number Street'",
    (9, "T51"): "City, under Who else had access to it?",
    (9, "T52"): "State, under Who else had access to it?",
    (9, "T53"): (
        "ZIP Code, under Who else had access to it?; the name's other widget is the institution's "
        "ZIP box"
    ),
    (9, "T54"): "City",
    (9, "T55"): "State",
    (9, "T56"): (
        "ZIP Code, the institution's; the name's other widget is the ZIP box of who else had "
        "access"
    ),
    # Page 10: line 22, the facility's block on the left, who else has access in the middle.
    (10, "T3"): "No",
    (10, "T4"): "Yes. Fill in the details.",
    (10, "T5"): "the box under Describe the contents",
    (10, "T6"): "Name of Storage Facility",
    (10, "T7"): "Name, under Who else has or had access to it?",
    (10, "T8"): "No, under Do you still have it?",
    (10, "T9"): "Yes, under Do you still have it?",
    (10, "T10"): "Number Street",
    (10, "T11"): "Number Street, under Who else has or had access to it?'s Name",
    (10, "T12"): "no words of its own: the second line under 'Number Street'",
    (10, "T13"): (
        "City, under Who else has or had access to it? (the page prints City, State and ZIP Code "
        "close together under this box's left part)"
    ),
    (10, "T14"): (
        "the box between the city box and the ZIP box of who else has or had access; the page "
        "prints 'ZIP Code' starting left of it, its captions bunched left of the boxes"
    ),
    (10, "T15"): (
        "the rightmost box of who else has or had access, right of every caption; the name's "
        "other widget is the facility's ZIP box"
    ),
    (10, "T16"): "City",
    (10, "T17"): "State",
    (10, "T18"): (
        "ZIP Code, the facility's; the name's other widget is the ZIP box of who else has or had "
        "access"
    ),
    # Page 10: line 23, the owner's block on the left, where the property is in the middle.
    (10, "T19"): "No",
    (10, "T20"): "Yes. Fill in the details.",
    (10, "T21"): "the box under Describe the property",
    (10, "T22"): "Owner’s Name",
    (10, "T23"): "$, under Value",
    (10, "T24"): "Number Street, under Where is the property?",
    (10, "T25"): "Number Street",
    (10, "T26"): (
        "no words of its own: the second line under 'Number Street', where the property is (that "
        "caption runs across the box's top edge)"
    ),
    (10, "T27"): "no words of its own: the second line under 'Number Street'",
    (10, "T28"): "City, where the property is",
    (10, "T29"): "State, where the property is",
    (10, "T30"): "ZIP Code, where the property is",
    (10, "T31"): "City",
    (10, "T32"): "State",
    (10, "T33"): "ZIP Code",
    # Page 10: line 24, the site's block on the left, the governmental unit's in the middle.
    (10, "T34"): "No",
    (10, "T35"): "Yes. Fill in the details.",
    (10, "T36"): "the box under Environmental law, if you know it",
    (10, "T37"): "Name of site",
    (10, "T38"): "Governmental unit",
    (10, "T39"): "the line under Date of notice",
    (10, "T40"): "Number Street",
    (10, "T41"): "Number Street, under Governmental unit (the unit's one street line)",
    (10, "T42"): "City, under Governmental unit",
    (10, "T43"): "State, under Governmental unit",
    (10, "T44"): "ZIP Code, under Governmental unit",
    (10, "T45"): "no words of its own: the second line under the site's 'Number Street'",
    (10, "T46"): "City",
    (10, "T47"): "State",
    (10, "T48"): "ZIP Code",
    # Page 11: line 25, the site's block on the left, the governmental unit's in the middle.
    (11, "T3"): "No",
    (11, "T4"): "Yes. Fill in the details.",
    (11, "T5"): "the box under Environmental law, if you know it",
    (11, "T6"): "Name of site",
    (11, "T7"): "Governmental unit",
    (11, "T8"): "the line under Date of notice",
    (11, "T9"): "Number Street",
    (11, "T10"): "Number Street, under Governmental unit (the unit's one street line)",
    (11, "T11"): "no words of its own: the second line under the site's 'Number Street'",
    (11, "T12"): "City, under Governmental unit",
    (11, "T13"): "State, under Governmental unit",
    (11, "T14"): "ZIP Code, under Governmental unit",
    (11, "T15"): "City",
    (11, "T16"): "State",
    (11, "T17"): "ZIP Code",
    # Page 11: line 26, the case title on the left, the court or agency in the middle.
    (11, "T18"): "No",
    (11, "T19"): "Yes. Fill in the details.",
    (11, "T20"): "Case title",
    (11, "T21"): "the box under Nature of the case",
    (11, "T22"): "Court Name",
    (11, "T23"): "Pending",
    (11, "T24"): "no words of its own: the second line under 'Case title'",
    (11, "T25"): "On appeal",
    (11, "T26"): "Number Street, under Court Name",
    (11, "T27"): "Concluded",
    (11, "T28"): "Case number",
    (11, "T29"): "City, under the court's Number Street",
    (11, "T30"): "State, under the court's Number Street",
    (11, "T31"): "ZIP Code, under the court's Number Street",
    # Page 11: line 27's five connection boxes, its Yes/No pair, then the first business's row
    # and the second's, each under its own headings.
    (11, "T32"): (
        "A sole proprietor or self-employed in a trade, profession, or other activity, either "
        "full-time or part-time"
    ),
    (11, "T33"): (
        "A member of a limited liability company (LLC) or limited liability partnership (LLP)"
    ),
    (11, "T34"): "A partner in a partnership",
    (11, "T35"): "An officer, director, or managing executive of a corporation",
    (11, "T36"): "An owner of at least 5% of the voting or equity securities of a corporation",
    (11, "T37"): "No. None of the above applies. Go to Part 12.",
    (11, "T38"): (
        "Yes. Check all that apply above and fill in the details below for each business."
    ),
    (11, "T39"): "Business Name, the first business's row",
    (11, "T40"): "the box under Describe the nature of the business, the first business's row",
    (11, "T41"): (
        "EIN: (its two cells before the printed dash, then seven), under Employer "
        "Identification number, the first business's row"
    ),
    (11, "T42"): "Number Street, the first business's row",
    (11, "T43"): (
        "no words of its own: the second line under 'Number Street', the first business's row"
    ),
    (11, "T44"): "the box under Name of accountant or bookkeeper, the first business's row",
    (11, "T45"): "From, under Dates business existed, the first business's row",
    (11, "T46"): "To, under Dates business existed, the first business's row",
    (11, "T47"): "City, the first business's row",
    (11, "T48"): "State, the first business's row",
    (11, "T49"): "ZIP Code, the first business's row",
    (11, "T50"): "Business Name, the second business's row",
    (11, "T51"): "the box under Describe the nature of the business, the second business's row",
    (11, "T52"): (
        "EIN: (its two cells before the printed dash, then seven), under Employer "
        "Identification number, the second business's row"
    ),
    (11, "T53"): "Number Street, the second business's row",
    (11, "T54"): (
        "no words of its own: the second line under 'Number Street', the second business's row"
    ),
    (11, "T55"): "the box under Name of accountant or bookkeeper, the second business's row",
    (11, "T56"): "From, under Dates business existed, the second business's row",
    (11, "T57"): (
        "To, under Dates business existed, the second business's row; the name's other widget "
        "is the third business's To box, on page 12"
    ),
    (11, "T58"): "City, the second business's row",
    (11, "T59"): "State, the second business's row",
    (11, "T60"): "ZIP Code, the second business's row",
    # Page 12: line 27, the third business's row, under its own headings.
    (12, "T3"): "Business Name, the third business's row",
    (12, "T4"): "the box under Describe the nature of the business, the third business's row",
    (12, "T5"): (
        "EIN: (its two cells before the printed dash, then seven), under Employer "
        "Identification number, the third business's row"
    ),
    (12, "T6"): "Number Street, the third business's row",
    (12, "T7"): (
        "no words of its own: the second line under 'Number Street', the third business's row"
    ),
    (12, "T8"): "the box under Name of accountant or bookkeeper, the third business's row",
    (12, "T9"): "City, the third business's row",
    (12, "T10"): "State, the third business's row",
    (12, "T11"): "ZIP Code, the third business's row",
    (12, "T12"): "From, under Dates business existed, the third business's row",
    (12, "T13"): (
        "To, under Dates business existed, the third business's row; the name's other widget is "
        "the second business's To box, on page 11"
    ),
    # Page 12: line 28.
    (12, "T14"): "No",
    (12, "T15"): "Yes. Fill in the details below.",
    (12, "T16"): "Name",
    (12, "T17"): "the line under Date issued (MM / DD / YYYY below it)",
    (12, "T18"): "Number Street",
    (12, "T19"): "no words of its own: the second line under 'Number Street'",
    (12, "T20"): "City",
    (12, "T21"): "State",
    (12, "T22"): "ZIP Code",
    # Page 12: "Did you attach additional pages…?", the attached-pages box (no binding, no row).
    (12, "T27"): "No",
    (12, "T28"): "Yes",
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
    elif cell == "still_have":
        choices = _choices(widgets, YES_NO)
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


def _line_26(index):
    """Line 26's No and Yes: two widgets of check26, whose other three are its status boxes (R-15).
    No ticks only through its rule and Yes only for the filer's own Yes, each a single box as line
    5's are, so an unanswered line ticks neither."""
    placed = []
    for tag, producer in (
        ("T18", {"rule": "affairs_line_26_no"}),
        ("T19", {"binding": "affairs.l26_answer"}),
    ):
        widgets = _named(index, "check26", tag)
        placed.append(
            _single(
                index,
                "check26",
                "checkbox",
                f"Line 26: {widgets[0]['option_text']}",
                tag=tag,
                choices=_one_box(widgets),
                **producer,
            )
        )
    return placed + _rows_of(index, 26)


def _line_27(index):
    """Line 27's five connection boxes, each printed only under its Yes (R-19), then its Yes/No
    pair and its rows."""
    placed = []
    for name, key in CONNECTION_BOXES:
        widgets = _named(index, name)
        placed.append(
            _single(
                index,
                name,
                "checkbox",
                f"Line 27: {widgets[0]['option_text']}",
                binding=f"affairs.{key}",
                choices=_one_box(widgets),
                conditional_on="affairs_l27_rows",
            )
        )
    placed.append(_answer(index, "check27a", 27, binding="affairs.l27_answer"))
    return placed + _rows_of(index, 27)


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
    # Lines 13-19 (4g-ii Task 3), then 20-24 (Task 4), then 25-28 (Task 5), after lines 1-12 and
    # each line after the one before, so the earlier lines' markers and rows stay as they were.
    for line in range(13, 26):
        placed.append(_answer(index, f"check{line}", line, binding=f"affairs.l{line}_answer"))
        placed += _rows_of(index, line)
    placed += _line_26(index)
    placed += _line_27(index)
    placed.append(_answer(index, "check28", 28, binding="affairs.l28_answer"))
    placed += _rows_of(index, 28)
    _all_placed(index, placed, range(13, 29))
    return placed


def _all_placed(index, placed, lines):
    """Stops the tool if a widget the index puts on one of the lines is left unplaced."""
    bound = {(w["page"], w["tag"]) for _, widgets in placed for w in widgets}
    left = sorted(
        (r["line"], r["page"], r["tag"], r["full_name"])
        for r in index
        if r["line"].isdigit() and int(r["line"]) in lines and (r["page"], r["tag"]) not in bound
    )
    if left:
        sys.exit(f"index widgets on lines {lines} left unplaced: {left}")


def _attached_pages(index):
    """Page 12's "Did you attach additional pages?" box, ticked from the parts (P6, R-34): its
    Yes and No states read off the index (CODE-5)."""
    states = _choices(_named(index, ATTACHED_PAGES_BOX), YES_NO)
    return {"box": ATTACHED_PAGES_BOX, "yes": states["yes"], "no": states["no"]}


def schema(index, template_sha256):
    """Form 107's schema: the header and lines 1-28, then page 12's kept boxes."""
    return {
        "form_type": FORM_TYPE,
        "template_filename": TEMPLATE,
        "template_version": template_sha256,
        "groups": GROUPS,
        "attached_pages": _attached_pages(index),
        "fields": [*(spec for spec, _ in _placed(index)), *PAGE_12_KEPT],
    }


# One widget the image check crops: the binding (None for the attached-pages box), its index row,
# the values key it is filled by, the value placed, the fill pass it is cropped from, the crop's
# file name and its clip (x0, y0, x1, y1, from the page's top left, as the index's rects).
Crop = namedtuple("Crop", "spec widget key value fill_pass file clip")

# How far a crop reaches past its widget, in points (left, top, right, bottom), by where the form
# prints the widget's words. Most text boxes: under or beside the box.
TEXT_REACH = (36, 10, 36, 12)
# A tick box: its words to its right. Line 6's two Yes/No pairs read alike up to their dollar
# figure, which prints further right.
BOX_REACH = (4, 3, 200, 3)
WIDE_BOX_REACH = (4, 3, 330, 3)
WIDE_BOXES = ("check6a", "check6b")
# Lines 21 and 22's "Do you still have it?" pairs: the question is printed above the two boxes,
# whose own words are only "No" and "Yes".
TALL_BOX_REACH = (24, 40, 60, 3)
TALL_BOXES = ("check21a", "check22a")
# Line 4's totals and year boxes, line 5's cells, line 9's case number and line 11's last 4 digits:
# a label printed out to the left, as far as the page's margin, 36 pt in.
MARGIN = 36
ROW_LABEL_BINDINGS = re.compile(
    r"affairs\.l5_\w+_rows\[\]\.\w+|affairs\.l9_rows\[\]\.case_number|affairs\.l11_rows\[\]\.last_4"
    r"|affairs\.l1[38]_rows\[\]\.relationship|affairs\.l19_rows\[\]\.trust_1"
)
# The cells whose words are their column's heading, above the line's first row: the crop runs up
# to 28 pt above row 1's box.
HEADING_BINDINGS = re.compile(
    r"affairs\.l[678]_rows\[\]\.(?:date_[123]|paid|owed|reason)"
    r"|affairs\.l9_rows\[\]\.nature"
    r"|affairs\.l10_rows\[\]\.(?:property|date|value)"
    r"|affairs\.l11_rows\[\]\.(?:action|date|amount)"
)
HEADING = 28
# Lines 13-28's column headings sit above each row's first box, and a row's second date, value or
# amount box a line lower: the crop runs 72 pt up. Lines 18 and 20 print their headings above row
# a alone, so row b's crops run up to them, 140 pt. Lines 21 and 22's who-else name, and line 23's
# where street, run up to the block's question above them. Line 27 prints its headings above each
# business's row.
PART_2_HEADING_BINDINGS = re.compile(
    r"affairs\.l1[34]_rows\[\]\.(?:description|date_[12]|value_[12])"
    r"|affairs\.l15_rows\[\]\.(?:description|insurance|date|value)"
    r"|affairs\.l1[67]_rows\[\]\.(?:description|date_[12]|amount_[12])"
    r"|affairs\.l18_rows\[\]\.(?:description|exchange|date)"
    r"|affairs\.l19_rows\[\]\.(?:description|date)"
    r"|affairs\.l20_rows\[\]\.(?:last_4|date|balance)"
    r"|affairs\.l2[12]_rows\[\]\.(?:access_name|contents)"
    r"|affairs\.l23_rows\[\]\.(?:where_street|description|value)"
    r"|affairs\.l2[45]_rows\[\]\.(?:law|date)"
    r"|affairs\.l26_rows\[\]\.nature"
    r"|affairs\.l27_rows\[\]\.(?:nature|ein|accountant|from|to)"
    r"|affairs\.l28_rows\[\]\.date"
)
PART_2_FAR_ROWS = (("f107_l18", 2), ("f107_l20", 2))
PART_2_HEADING = (36, 72, 36, 12)
PART_2_HEADING_FAR = (36, 140, 36, 12)


def _clip(rect, reach):
    left, top, right, bottom = reach
    x0, y0, x1, y1 = rect
    return (x0 - left, y0 - top, x1 + right, y1 + bottom)


def _text_reach(spec, widget, first_rows):
    """A text box's reach: to the margin for a row label, to the heading above row 1 for a column
    heading, else the words under or beside it."""
    x0, y0 = widget["rect"][:2]
    binding = spec["binding"] or ""
    if (spec["rule"] or "").endswith(("_total", "_year")) or ROW_LABEL_BINDINGS.fullmatch(binding):
        return (x0 - MARGIN, 30, 36, 30)
    if HEADING_BINDINGS.fullmatch(binding):
        # The three dates stack under one heading, above the first.
        heading_of = re.sub(r"date_[23]$", "date_1", binding)
        first_row_top = first_rows[(spec["repeat"], heading_of)][1]
        return (36, y0 - first_row_top + HEADING, 36, 12)
    if PART_2_HEADING_BINDINGS.fullmatch(binding):
        far = (spec["repeat"], spec["row"]) in PART_2_FAR_ROWS
        return PART_2_HEADING_FAR if far else PART_2_HEADING
    return TEXT_REACH


def _marker(n):
    """The nth text marker, from 0: A … Z, then AA, AB, … ZZ."""
    letters = string.ascii_uppercase
    if n < len(letters):
        return letters[n]
    n -= len(letters)
    if n >= len(letters) ** 2:
        sys.exit("more text bindings than two-letter markers")
    return letters[n // len(letters)] + letters[n % len(letters)]


def _values_key(spec):
    """The key a binding fills, as fill_resolver._key spells it."""
    if spec.get("tag") is None:
        return spec["pdf_field"]
    return f"{spec['pdf_field']}@{spec['page']}:{spec['tag']}"


def _box_crops(spec, widgets, key, states):
    """A box's widgets, each cropped from the pass that ticks its own state: pass n places the
    nth of the binding's export states."""
    crops = []
    for w in widgets:
        state = export_state(w["on_state"])
        n = states.index(state) + 1
        reach = WIDE_BOX_REACH if w["full_name"] in WIDE_BOXES else BOX_REACH
        if w["full_name"] in TALL_BOXES:
            reach = TALL_BOX_REACH
        file = f"p{w['page']}_{w['tag']}_s{n}.png"
        crops.append(Crop(spec, w, key, state, n, file, _clip(w["rect"], reach)))
    return crops


def _crops(index):
    """Every widget the image check crops, in the schema's order: each widget the form's lines
    bind (the header's name and court are no line's), then the attached-pages box."""
    placed = _placed(index)
    first_rows = {
        (spec["repeat"], spec["binding"]): widgets[0]["rect"]
        for spec, widgets in placed
        if spec["row"] == 1
    }
    crops = []
    codes = 0
    for spec, widgets in placed:
        if spec["rule"] in HEADER_RULES:
            continue
        key = _values_key(spec)
        if spec["type"] == "text":
            code = _marker(codes)
            codes += 1
            crops += [
                Crop(
                    spec,
                    w,
                    key,
                    code,
                    1,
                    f"p{w['page']}_{w['tag']}.png",
                    _clip(w["rect"], _text_reach(spec, w, first_rows)),
                )
                for w in widgets
            ]
        else:
            states = list(dict.fromkeys(spec["choices"].values()))
            crops += _box_crops(spec, widgets, key, states)
    attached = _attached_pages(index)
    crops += _box_crops(
        None,
        _named(index, ATTACHED_PAGES_BOX),
        ATTACHED_PAGES_BOX,
        [attached["no"], attached["yes"]],
    )
    return crops


def _seen(crop):
    """The words the builder read off a crop; a crop not yet viewed stops the tool."""
    seen = SEEN.get((crop.widget["page"], crop.widget["tag"]))
    if seen is None:
        sys.exit(f"crop {crop.file} has no SEEN entry: run render and view it")
    return seen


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


def _clause(crop):
    """One widget's image check, as its addendum row records it (R-19): the index's words, the
    words read off the crop, the value placed and the crop."""
    w = crop.widget
    beside = f" ('{w['option_text']}')" if w["on_state"] else ""
    return (
        f"index p{w['page']} {w['tag']} '{w['label']}'{beside}; image check: label read "
        f"'{_seen(crop)}'; value placed '{crop.value}'; crop {crop.file} (build_form_107.py render)"
    )


def _evidence(spec, crops):
    clauses = ". ".join(_clause(crop) for crop in crops)
    return (
        f'{clauses}. {_basis(spec)}. Debtor 2\'s boxes, the "Same as Debtor 1" boxes, the case '
        "number and the amended-filing box stay unbound (P10, R-36). Read by "
        "test_form_107_schema.py, test_form_107_prints.py and tier 1."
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


def addendum_rows(index):
    """One confirmed addendum row a binding this tool writes, keyed by (box, the whole binding
    key), in the schema's order; the district keeps its audit row, and of PAGE_12_KEPT only the
    paid-help pair has a row of its own. The attached-pages box is cropped and
    read, but it is no binding, so it has no row."""
    crops = _crops(index)
    for crop in crops:
        _seen(crop)  # every crop viewed, the attached-pages box's included
    cropped = {(crop.widget["page"], crop.widget["tag"]) for crop in crops}
    if set(SEEN) - cropped:
        sys.exit(f"SEEN names widgets render doesn't crop: {sorted(set(SEEN) - cropped)}")
    of_binding = {}
    for crop in crops:
        if crop.spec is not None:
            of_binding.setdefault((crop.key, _producer(crop.spec)), []).append(crop)
    rows = []
    for spec, _ in _placed(index):
        if spec["rule"] == "district_name":
            continue
        producer = _producer(spec)
        kept = KEPT_EVIDENCE.get((spec["pdf_field"], producer))
        rows.append(_row(spec, kept or _evidence(spec, of_binding[(_values_key(spec), producer)])))
    for spec in PAGE_12_KEPT:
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
    return schema(index, sha256), addendum_rows(index)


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
        printed_in = {
            "l9_rows.case_title": CASE_TITLE_HALVES,
            "l26_rows.case_title": L26_CASE_TITLE_HALVES,
            "l19_rows.trust": TRUST_HALVES,
            "l6_rows.other_text": OTHER_WORDS,
            "l20_rows.other_text": L20_OTHER_WORDS,
        }
        bindings = printed_in.get(key) or (f"affairs.{list_name}[].{cell}",)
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


def render(out_dir, unseen=False):
    """
    The image check's crops (R-19), regenerated and never committed. Each text binding takes its
    marker and every box its pass's state, through the filler's own check() and fill(); each
    crop is its widget outlined in red, with its printed words, at 3×, from the pass that fills
    it. markers.json gives each marker's values key and binding. `unseen` writes only the crops
    whose (page, tag) has no SEEN entry, from the same fill passes and markers (R2-13).
    """
    import fitz

    _setup_django()
    from apps.forms.services.pdf_filler import PDFFormFiller
    from apps.forms.services.widgets import template_widgets

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    crops = _crops(_index())
    boxes = {(w.full_name, w.page, w.tag): w for w in template_widgets(TEMPLATE)}
    for crop in crops:
        w = crop.widget
        if crop.spec is not None and crop.spec["type"] == "text":
            box = boxes[(w["full_name"], w["page"], w["tag"])]
            if len(crop.value) > _cap(TEMPLATE, box):
                sys.exit(f"marker {crop.value!r} is longer than {box.key}'s cap")
    filled = {}
    for n in sorted({crop.fill_pass for crop in crops}):
        values = {crop.key: crop.value for crop in crops if crop.fill_pass == n}
        filled[n] = PDFFormFiller().fill(FORM_TYPE, values)
    written = [
        crop
        for crop in crops
        if not unseen or (crop.widget["page"], crop.widget["tag"]) not in SEEN
    ]
    for crop in written:
        w = crop.widget
        with fitz.open("pdf", filled[crop.fill_pass]) as doc:
            page = doc[w["page"] - 1]
            page.draw_rect(fitz.Rect(w["rect"]), color=(1, 0, 0), width=0.6)
            clip = fitz.Rect(crop.clip) & page.rect
            page.get_pixmap(matrix=fitz.Matrix(3, 3), clip=clip).save(out / crop.file)
    markers = {
        crop.value: {"key": crop.key, "binding": _producer(crop.spec), "crop": crop.file}
        for crop in written
        if crop.spec is not None and crop.spec["type"] == "text"
    }
    (out / "markers.json").write_text(dumps(markers))
    print(f"crops: {len(written)} in {out}; passes: {len(filled)}; markers: {len(markers)}")


USAGE = "usage: build_form_107.py [render <out_dir> [--unseen]]"


def main():
    args = sys.argv[1:]
    if args[:1] == ["render"]:
        if len(args) not in (2, 3) or args[2:] not in ([], ["--unseen"]):
            sys.exit(USAGE)
        render(args[1], unseen=args[2:] == ["--unseen"])
        return
    if args:
        sys.exit(USAGE)
    built, rows = build()
    (SCHEMAS_DIR / f"{FORM_TYPE}.json").write_text(dumps(built))
    (SCHEMAS_DIR / f"{FORM_TYPE}.limits.json").write_text(dumps(limits()))
    ADDENDUM.write_text(merged_text(ADDENDUM.read_text(), rows))
    print(f"bindings for {FORM_TYPE}: {len(built['fields'])}; addendum rows: {len(rows)}")


if __name__ == "__main__":
    main()
