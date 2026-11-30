"""What step 10, The last few years, part 1, still leaves open on Form 107 lines 2 and 4-12
(forms step 4f-ii, PD §4.1), and what step 11, part 2, leaves open on lines 13-28 (4g-ii, D§5).
Each step is a part (`AffairsPart`): the record it saves, its lines and their lists.

A line left unanswered is a gate: Form 107 has no blank for its Yes or No, so Complete waits.
Line 6 asks one question for consumer debts and another for business debts or neither (Form 101
line 16), so it has no gate while line 16 is unanswered (P2), and an answer given to the other
question is a gate to answer again (B51). Everything else a Yes leaves open is a detail, which
Complete lets through: no row, a row missing a box the form asks (R-23), a date or an amount the
form can't read (it prints blank, B47), line 6's or line 20's Other with no words (R-25), a last 4
that isn't four digits (R-24), line 27 with no connection ticked (G7), an EIN the form can't print
(R-21) or that is the filer's own SSN or ITIN (G14), and a text too long for its box, named by its
row's place in its list (R-26), measured where that row prints (`affairs_fit.too_long`) or counted
over its cap.

A row counts only when one of its cells holds more than spaces. Rows under a No, and line 6's
rows under the other question, print nothing and are judged by nothing.

Only `completion_gaps` imports this module, and only inside its function, so reading
form_107.limits.json here keeps it off model import and off build_form_107.py's own start (R-1,
CODE-13). `Gap`, the row sentence and the forms' measure are imported inside the function: the
measure imports most of the forms app.
"""

import json
from collections import namedtuple
from collections.abc import Mapping
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.forms.services.answer_records import (
    _secret_numbers,
    branch_of,
    is_counted_row,
    is_ein_shaped,
    is_last_4,
    is_mm_dd_yyyy,
    is_plain_amount,
    printed_ein,
)

from .models import (
    AFFAIRS_AMOUNT_CELLS,
    AFFAIRS_DATE_CELLS,
    FinancialAffairsAnswers,
    PropertyAffairsAnswers,
)

# Approved by the owner (owner-copy.md, F7). The browser's copies are in
# frontend/src/constants/copy.ts.
# DRAFT: counsel C-41
AFFAIRS_GATE_L2 = "Say whether you have lived anywhere else in the last 3 years."
# DRAFT: counsel C-41
AFFAIRS_GATE_L4 = (
    "Say whether you had income from a job or a business this year or in the two calendar years "
    "before."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L5 = (
    "Say whether you had any other income this year or in the two calendar years before."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L6 = (
    "Say whether you made any payments to creditors that line 6 asks about. Line 6 counts back "
    "90 days from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L7 = (
    "Say whether you made a payment on a debt you owed an insider. Line 7 says who is an insider "
    "and counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L8 = (
    "Say whether you made a payment or transferred property on a debt that benefited an insider. "
    "Line 8 says who is an insider and counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L9 = (
    "Say whether you were a party in any lawsuit, court action or administrative proceeding. "
    "Line 9 counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L10 = (
    "Say whether any of your property was repossessed, foreclosed, garnished, attached, seized or "
    "levied. Line 10 counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L11 = (
    "Say whether a bank or other creditor set off money from your accounts or refused to make a "
    "payment because you owed a debt. Line 11 counts back 90 days from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L12 = (
    "Say whether any of your property was held by an official that line 12 names. Line 12 counts "
    "back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L6_STALE = (
    "You changed your answer about your debts, so Form 107 line 6 asks a different question. "
    "Answer it again."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L2_NONE = "Add the earlier address."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L4_NONE = "Enter your income for at least one of the three years."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L5_NONE = "Add a source of other income."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L6_NONE = "Add the creditor you paid."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L7_NONE = "Add the insider payment."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L8_NONE = "Add the payment."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L9_NONE = "Add the case."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L10_NONE = "Add the property."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L11_NONE = "Add what the creditor did."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L12_NONE = "Say what property was held and who held it."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L2_ROW = (
    "Each earlier address on line 2 needs its street, city, state and ZIP, and the dates you "
    "lived there."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L5_ROW = "Each income source on line 5 needs a description and an amount."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L6_ROW = (
    "Each creditor on line 6 needs its name, a date of payment and the total amount paid."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L7_ROW = (
    "Each insider payment on line 7 needs the insider's name, a date of payment and the total "
    "amount paid."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L8_ROW = (
    "Each payment on line 8 needs the insider's name, a date of payment and the total amount paid."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L9_ROW = "Each case on line 9 needs a case title and a status."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L10_ROW = (
    "Each property on line 10 needs a description, the creditor's name, a date and a value."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L11_ROW = (
    "Each action on line 11 needs the creditor's name, what the creditor did, the date and the "
    "amount."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L6_OTHER = "Say what each line 6 payment marked Other was for."
# OC's AFFAIRS_DETAIL_L{N}_DATE and _AMOUNT, one sentence each with the line filled in
# DRAFT: counsel C-41
AFFAIRS_DETAIL_DATE = "A date is written as MM/DD/YYYY. Check the dates on line {line}."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_AMOUNT = "Check each amount you entered on line {line}."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L11_LAST_4 = (
    "Line 11 asks for only the last 4 digits of the account number. Check what you typed."
)

# Step 11's, Form 107 lines 13-28 (owner-copy.md §2.2-§2.5 and G14, 4g-ii)
# DRAFT: counsel C-41
AFFAIRS_GATE_L13 = (
    "Say whether you gave gifts with a total value of more than $600 per person. Line 13 counts "
    "back 2 years from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L14 = (
    "Say whether you gave gifts or contributions with a total value of more than $600 to any "
    "charity. Line 14 counts back 2 years from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L15 = (
    "Say whether you lost anything because of theft, fire, other disaster or gambling. Line 15 "
    "counts back 1 year from the day you file. It also covers the time since you filed."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L16 = (
    "Say whether you, or anyone acting for you, paid or transferred property to anyone you "
    "consulted. The form means anyone you consulted about seeking bankruptcy or preparing a "
    "bankruptcy petition. Line 16 counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L17 = (
    "Say whether you, or anyone acting for you, paid or transferred property to anyone who "
    "promised to help you deal with your creditors or to make payments to your creditors. Line 17 "
    "counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L18 = (
    "Say whether you sold, traded or transferred property to anyone. This does not include "
    "property transferred in the ordinary course of your business or financial affairs. Line 18 "
    "counts back 2 years from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L19 = (
    "Say whether you transferred property to a self-settled trust or similar device of which you "
    "are a beneficiary. Line 19 counts back 10 years from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L20 = (
    "Say whether any financial account or instrument held in your name or for your benefit was "
    "closed, sold, moved or transferred. Line 20 counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L21 = (
    "Say whether you now have a safe deposit box or other depository. It covers securities, cash "
    "or other valuables. Also say whether you had one within 1 year before you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L22 = (
    "Say whether you stored property in a storage unit or a place other than your home. Line 22 "
    "counts back 1 year from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L23 = (
    "Say whether you hold or control property that someone else owns. This includes property you "
    "borrowed, are storing or hold in trust for someone."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L24 = (
    "Say whether a governmental unit has told you that you may be liable or potentially liable "
    "under an environmental law. This includes a notice that you are in violation of one. Line 24 "
    "covers a notice no matter when it happened."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L25 = (
    "Say whether you have told a governmental unit about a release of hazardous material. Line 25 "
    "covers a release no matter when it happened."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L26 = (
    "Say whether you have been a party in a judicial or administrative proceeding. It must be "
    "under an environmental law. This includes settlements and orders. Line 26 covers a "
    "proceeding no matter when it happened."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L27 = (
    "Say whether you owned a business or had any of the connections to a business that line 27 "
    "lists. Line 27 counts back 4 years from the day you file."
)
# DRAFT: counsel C-41
AFFAIRS_GATE_L28 = (
    "Say whether you gave a financial statement about your business to anyone. This includes "
    "financial institutions, creditors and other parties. Line 28 counts back 2 years from the "
    "day you file."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L13_NONE = "Add the gift."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L14_NONE = "Add the gift or contribution."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L15_NONE = "Add the loss."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L16_NONE = "Add the payment or transfer to the person you consulted."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L17_NONE = "Add the payment or transfer."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L18_NONE = "Add the transfer."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L19_NONE = "Add the transfer to the trust."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L20_NONE = "Add the account."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L21_NONE = "Add the safe deposit box."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L22_NONE = "Add the storage unit."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L23_NONE = "Add the property you hold for someone else."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L24_NONE = "Add the site you were notified about."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L25_NONE = "Add the site of the release."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L26_NONE = "Add the environmental case."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L27_NONE = "Add the business."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L28_NONE = "Add the financial statement."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L13_ROW = (
    "Each gift on line 13 needs a description, the person's name, a date and a value."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L14_ROW = (
    "Each gift on line 14 needs a description, the charity's name, a date and a value."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L15_ROW = "Each loss on line 15 needs a description, a date and a value."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L16_ROW = (
    "Each payment on line 16 needs the name of the person paid, a date and an amount."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L17_ROW = (
    "Each payment on line 17 needs the name of the person paid, a date and an amount."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L18_ROW = (
    "Each transfer on line 18 needs the name of the person who received it, a description and a "
    "date."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L19_ROW = (
    "Each transfer on line 19 needs the trust's name, a description and a date."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L20_ROW = (
    "Each account on line 20 needs the institution's name, the date it was closed, sold, moved or "
    "transferred. It also needs the last balance."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L21_ROW = (
    "Each safe deposit box on line 21 needs the institution's name and a description of the "
    "contents."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L22_ROW = (
    "Each storage unit on line 22 needs the facility's name and a description of the contents."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L23_ROW = (
    "Each property on line 23 needs the owner's name, a description and a value."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L24_ROW = (
    "Each site on line 24 needs the site's name, the governmental unit's name and the date of "
    "notice."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L25_ROW = (
    "Each site on line 25 needs the site's name, the governmental unit's name and the date of "
    "notice."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L26_ROW = "Each case on line 26 needs a case title and a status."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L27_ROW = "Each business on line 27 needs a business name and a From date."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L28_ROW = (
    "Each statement on line 28 needs the name of who received it and the date issued."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L27_BOXES = "Check each kind of connection to a business that applies on line 27."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L20_LAST_4 = (
    "Line 20 asks for only the last 4 digits of the account number. Check what you typed."
)
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L27_EIN = "An EIN has 9 digits. Check the EIN on line 27."
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L20_OTHER = "Say what each line 20 account marked Other was."
# Fixed words, never the number (G14): an EIN equal to the filer's own SSN or ITIN prints blank
# DRAFT: counsel C-41
AFFAIRS_DETAIL_L27_EIN_SAME = (
    "The EIN on line 27 is the same as a Social Security number or ITIN you gave. Check the EIN "
    "on line 27."
)

# Each list's rows named in a too-long sentence by line and number, never by a typed name (R-22)
# DRAFT: counsel C-41
AFFAIRS_ROW_NOUNS: dict[str, str] = {
    "l2_rows": "earlier address",
    "l5_current_rows": "income source",
    "l5_last_rows": "income source",
    "l5_prior_rows": "income source",
    "l6_rows": "creditor",
    "l7_rows": "insider payment",
    "l8_rows": "payment",
    "l9_rows": "case",
    "l10_rows": "property",
    "l11_rows": "action",
    "l13_rows": "gift",
    "l14_rows": "gift",
    "l15_rows": "loss",
    "l16_rows": "payment",
    "l17_rows": "payment",
    "l18_rows": "transfer",
    "l19_rows": "transfer",
    "l20_rows": "account",
    "l21_rows": "safe deposit box",
    "l22_rows": "storage unit",
    "l23_rows": "property",
    "l24_rows": "site",
    "l25_rows": "site",
    "l26_rows": "case",
    "l27_rows": "business",
    "l28_rows": "financial statement",
}

# The boxes each row needs, exactly those OC's "Each … needs …" sentences name (R-23, G8); each
# inner tuple is "any one of". The reasons, every address (PF-2), every amount still owed, line 27's
# To date and lines 21-22's "Do you still have it?" are not required.
_L5_REQUIRED = (("source",), ("amount",))
_PAYMENT_REQUIRED = (("name",), ("date_1", "date_2", "date_3"), ("paid",))
_GIFT_REQUIRED = (("description",), ("name",), ("date_1", "date_2"), ("value_1", "value_2"))
_HELP_REQUIRED = (("name",), ("date_1", "date_2"), ("amount_1", "amount_2"))
_ACCESS_REQUIRED = (("name",), ("contents",))
_SITE_REQUIRED = (("site_name",), ("unit_name",), ("date",))
REQUIRED_CELLS: dict[str, tuple[tuple[str, ...], ...]] = {
    "l2_rows": (("street",), ("city",), ("state",), ("zip",), ("from",), ("to",)),
    "l5_current_rows": _L5_REQUIRED,
    "l5_last_rows": _L5_REQUIRED,
    "l5_prior_rows": _L5_REQUIRED,
    "l6_rows": _PAYMENT_REQUIRED,
    "l7_rows": _PAYMENT_REQUIRED,
    "l8_rows": _PAYMENT_REQUIRED,
    "l9_rows": (("case_title",), ("status",)),
    "l10_rows": (("property",), ("name",), ("date",), ("value",)),
    "l11_rows": (("name",), ("action",), ("date",), ("amount",)),
    "l13_rows": _GIFT_REQUIRED,
    "l14_rows": _GIFT_REQUIRED,
    "l15_rows": (("description",), ("date",), ("value",)),
    "l16_rows": _HELP_REQUIRED,
    "l17_rows": _HELP_REQUIRED,
    "l18_rows": (("name",), ("description",), ("date",)),
    "l19_rows": (("trust",), ("description",), ("date",)),
    "l20_rows": (("name",), ("date",), ("balance",)),
    "l21_rows": _ACCESS_REQUIRED,
    "l22_rows": _ACCESS_REQUIRED,
    "l23_rows": (("name",), ("description",), ("value",)),
    "l24_rows": _SITE_REQUIRED,
    "l25_rows": _SITE_REQUIRED,
    "l26_rows": (("case_title",), ("status",)),
    "l27_rows": (("name",), ("from",)),
    "l28_rows": (("name",), ("date",)),
}

# Each line step 10 asks, in the form's order, with its gate, its lists and its "add one" detail;
# the gates and details of step 11's lines 13-28 join the same line-keyed tables.
_LINES = (2, 4, 5, 6, 7, 8, 9, 10, 11, 12)
_GATE_OF_LINE = {
    2: AFFAIRS_GATE_L2,
    4: AFFAIRS_GATE_L4,
    5: AFFAIRS_GATE_L5,
    6: AFFAIRS_GATE_L6,
    7: AFFAIRS_GATE_L7,
    8: AFFAIRS_GATE_L8,
    9: AFFAIRS_GATE_L9,
    10: AFFAIRS_GATE_L10,
    11: AFFAIRS_GATE_L11,
    12: AFFAIRS_GATE_L12,
    13: AFFAIRS_GATE_L13,
    14: AFFAIRS_GATE_L14,
    15: AFFAIRS_GATE_L15,
    16: AFFAIRS_GATE_L16,
    17: AFFAIRS_GATE_L17,
    18: AFFAIRS_GATE_L18,
    19: AFFAIRS_GATE_L19,
    20: AFFAIRS_GATE_L20,
    21: AFFAIRS_GATE_L21,
    22: AFFAIRS_GATE_L22,
    23: AFFAIRS_GATE_L23,
    24: AFFAIRS_GATE_L24,
    25: AFFAIRS_GATE_L25,
    26: AFFAIRS_GATE_L26,
    27: AFFAIRS_GATE_L27,
    28: AFFAIRS_GATE_L28,
}
_LISTS_OF_LINE = {
    2: ("l2_rows",),
    5: FinancialAffairsAnswers.L5_LIST_KEYS,
    6: ("l6_rows",),
    7: ("l7_rows",),
    8: ("l8_rows",),
    9: ("l9_rows",),
    10: ("l10_rows",),
    11: ("l11_rows",),
}
_NONE_OF_LINE = {
    2: AFFAIRS_DETAIL_L2_NONE,
    4: AFFAIRS_DETAIL_L4_NONE,
    5: AFFAIRS_DETAIL_L5_NONE,
    6: AFFAIRS_DETAIL_L6_NONE,
    7: AFFAIRS_DETAIL_L7_NONE,
    8: AFFAIRS_DETAIL_L8_NONE,
    9: AFFAIRS_DETAIL_L9_NONE,
    10: AFFAIRS_DETAIL_L10_NONE,
    11: AFFAIRS_DETAIL_L11_NONE,
    12: AFFAIRS_DETAIL_L12_NONE,
    13: AFFAIRS_DETAIL_L13_NONE,
    14: AFFAIRS_DETAIL_L14_NONE,
    15: AFFAIRS_DETAIL_L15_NONE,
    16: AFFAIRS_DETAIL_L16_NONE,
    17: AFFAIRS_DETAIL_L17_NONE,
    18: AFFAIRS_DETAIL_L18_NONE,
    19: AFFAIRS_DETAIL_L19_NONE,
    20: AFFAIRS_DETAIL_L20_NONE,
    21: AFFAIRS_DETAIL_L21_NONE,
    22: AFFAIRS_DETAIL_L22_NONE,
    23: AFFAIRS_DETAIL_L23_NONE,
    24: AFFAIRS_DETAIL_L24_NONE,
    25: AFFAIRS_DETAIL_L25_NONE,
    26: AFFAIRS_DETAIL_L26_NONE,
    27: AFFAIRS_DETAIL_L27_NONE,
    28: AFFAIRS_DETAIL_L28_NONE,
}
_ROW_OF_LINE = {
    2: AFFAIRS_DETAIL_L2_ROW,
    5: AFFAIRS_DETAIL_L5_ROW,
    6: AFFAIRS_DETAIL_L6_ROW,
    7: AFFAIRS_DETAIL_L7_ROW,
    8: AFFAIRS_DETAIL_L8_ROW,
    9: AFFAIRS_DETAIL_L9_ROW,
    10: AFFAIRS_DETAIL_L10_ROW,
    11: AFFAIRS_DETAIL_L11_ROW,
    13: AFFAIRS_DETAIL_L13_ROW,
    14: AFFAIRS_DETAIL_L14_ROW,
    15: AFFAIRS_DETAIL_L15_ROW,
    16: AFFAIRS_DETAIL_L16_ROW,
    17: AFFAIRS_DETAIL_L17_ROW,
    18: AFFAIRS_DETAIL_L18_ROW,
    19: AFFAIRS_DETAIL_L19_ROW,
    20: AFFAIRS_DETAIL_L20_ROW,
    21: AFFAIRS_DETAIL_L21_ROW,
    22: AFFAIRS_DETAIL_L22_ROW,
    23: AFFAIRS_DETAIL_L23_ROW,
    24: AFFAIRS_DETAIL_L24_ROW,
    25: AFFAIRS_DETAIL_L25_ROW,
    26: AFFAIRS_DETAIL_L26_ROW,
    27: AFFAIRS_DETAIL_L27_ROW,
    28: AFFAIRS_DETAIL_L28_ROW,
}
# A line whose rows tick Other beside words of their own, and one whose rows give a last 4
_OTHER_OF_LINE = {6: AFFAIRS_DETAIL_L6_OTHER, 20: AFFAIRS_DETAIL_L20_OTHER}
_LAST_4_OF_LINE = {11: AFFAIRS_DETAIL_L11_LAST_4, 20: AFFAIRS_DETAIL_L20_LAST_4}
# Every row list's cells, as its record stores them (the list names are disjoint)
_LIST_CELLS: dict[str, tuple[str, ...]] = {
    **FinancialAffairsAnswers.LIST_CELLS,
    **PropertyAffairsAnswers.LIST_CELLS,
}
# A cell whose cap counts its words trimmed, as its box prints them (R-26, Ruling 4gii-9); every
# other cell counts as stored (DIG-564)
_TRIMMED = frozenset({("l20_rows", "other_text")})

# The line-keyed tables above are one table each, since no line is asked on two steps; a part
# names the record its step saves, the step, the lines it asks and each line's lists (R-16).
AffairsPart = namedtuple("AffairsPart", "record_attr step lines lists_of_line")
PART_1 = AffairsPart("financial_affairs", "last_few_years_1", _LINES, _LISTS_OF_LINE)
PART_2 = AffairsPart(
    "property_affairs",
    "last_few_years_2",
    tuple(range(13, 29)),
    {n: (f"l{n}_rows",) for n in range(13, 29)},
)


def _read_affairs_limits() -> dict:
    # Read unconditionally: a missing file fails at import, never as a text with no cap
    path = Path(settings.FORM_SCHEMAS_DIRECTORY) / "form_107.limits.json"
    read = json.loads(path.read_text())
    caps, labels = read.get("caps"), read.get("cell_labels")
    if not caps:
        raise ImproperlyConfigured("form_107.limits.json has no caps")
    if not labels:
        raise ImproperlyConfigured("form_107.limits.json has no cell_labels")
    # 4f-ii-R9: only a labelled cell is capped, measured or named
    differing = sorted(set(caps) ^ set(labels))
    if differing:
        raise ImproperlyConfigured(
            f"{differing[0]} is in only one of caps and cell_labels in form_107.limits.json"
        )
    return read


_LIMITS = _read_affairs_limits()
CAPS: dict[str, int] = _LIMITS["caps"]
# {label} in DETAIL_TOO_LONG_ROW, approved by the owner (owner-copy.md §5)
# DRAFT: counsel C-41
CELL_LABELS: dict[str, str] = _LIMITS["cell_labels"]


def _blank(value) -> bool:
    return not isinstance(value, str) or not value.strip()


def _counted(rows) -> list[dict]:
    """The rows of a list that count (`is_counted_row`)."""
    if not isinstance(rows, list):
        return []
    return [row for row in rows if is_counted_row(row)]


def _given(list_name: str, row: Mapping, cell: str) -> bool:
    """Whether a row gives a cell: more than spaces, and on line 2 a state of two letters once
    trimmed, the claims rule (Ruling PF-2, `claims.address_missing`)."""
    value = row.get(cell)
    if list_name == "l2_rows" and cell == "state":
        state = value.strip() if isinstance(value, str) else ""
        return len(state) == 2 and state.isalpha()
    return not _blank(value)


def _misshapen(rows: list[dict], cells, shaped) -> bool:
    """Whether a row holds a non-blank cell of `cells` that `shaped` rejects."""
    return any(not _blank(row.get(c)) and not shaped(row[c]) for row in rows for c in cells)


def _line_6_matches(answers: Mapping, debt_nature) -> bool:
    """Line 6 was answered for the question Form 101 line 16 now asks (R-5)."""
    branch = branch_of(debt_nature)
    return branch is not None and answers.get("l6_branch") == branch


def _line_is_yes(line: int, answers: Mapping, debt_nature) -> bool:
    """A line answered Yes, and line 6 only for the question it was answered for: the line's
    rows print (`derivations._affairs_l6_rows`) and its details are asked."""
    if answers.get(f"l{line}_answer") != "yes":
        return False
    return line != 6 or _line_6_matches(answers, debt_nature)


def rows_print(answers: Mapping, debt_nature, part: AffairsPart = PART_1) -> tuple[str, ...]:
    """The part's lists whose rows print, in line order."""
    return tuple(
        name
        for line, lists in part.lists_of_line.items()
        if _line_is_yes(line, answers, debt_nature)
        for name in lists
    )


def measured_cells(list_name: str, row: Mapping) -> list[str]:
    """A row's cells that a too-long detail can name, in the record's cell order: the labelled
    ones (4f-ii-R9), the other reason of line 6 and the other text of line 20 only beside their
    Other tick, as the sheet prints them (`answer_records._paid_for`)."""
    return [
        cell
        for cell in _LIST_CELLS[list_name]
        if f"{list_name}.{cell}" in CELL_LABELS
        and (cell != "other_text" or row.get("other") == "yes")
    ]


def debt_nature_of(session):
    """Form 101 line 16's answer, or None while unanswered."""
    record = getattr(session, "petition_answers", None)
    return (record.get_answers() if record else {}).get("debt_nature")


def _gates(answers: Mapping, debt_nature, part: AffairsPart = PART_1) -> list[str]:
    gates = []
    for line in part.lines:
        if line == 6:
            # P2: no line 16 answer, no line 6 question; B51: an answer for the other question
            if branch_of(debt_nature) is None:
                continue
            if answers.get("l6_answer") is None:
                gates.append(AFFAIRS_GATE_L6)
            elif not _line_6_matches(answers, debt_nature):
                gates.append(AFFAIRS_GATE_L6_STALE)
        elif answers.get(f"l{line}_answer") is None:
            gates.append(_GATE_OF_LINE[line])
    return gates


def _line_details(line: int, answers: Mapping, part: AffairsPart = PART_1) -> list[str]:
    """One line's details under its Yes, each sentence at most once, in PD §4.1's order."""
    if line == 4:
        amounts = [answers.get(key) for key in FinancialAffairsAnswers.L4_AMOUNT_KEYS]
        if all(map(_blank, amounts)):
            return [AFFAIRS_DETAIL_L4_NONE]
        if any(not _blank(a) and not is_plain_amount(a) for a in amounts):
            return [AFFAIRS_DETAIL_AMOUNT.format(line=4)]
        return []
    if line == 12:
        return [] if _counted(answers.get("l12_statement")) else [AFFAIRS_DETAIL_L12_NONE]

    by_list = {name: _counted(answers.get(name)) for name in part.lists_of_line[line]}
    if not any(by_list.values()):
        return [_NONE_OF_LINE[line]]
    rows = [row for listed in by_list.values() for row in listed]
    cells = {cell for name in by_list for cell in _LIST_CELLS[name]}
    details = []
    if any(
        not any(_given(name, row, cell) for cell in group)
        for name, listed in by_list.items()
        for row in listed
        for group in REQUIRED_CELLS[name]
    ):
        details.append(_ROW_OF_LINE[line])
    other = _OTHER_OF_LINE.get(line)
    if other and any(row.get("other") == "yes" and _blank(row.get("other_text")) for row in rows):
        details.append(other)
    if _misshapen(rows, cells & AFFAIRS_DATE_CELLS, is_mm_dd_yyyy):
        details.append(AFFAIRS_DETAIL_DATE.format(line=line))
    if _misshapen(rows, cells & AFFAIRS_AMOUNT_CELLS, is_plain_amount):
        details.append(AFFAIRS_DETAIL_AMOUNT.format(line=line))
    last_4 = _LAST_4_OF_LINE.get(line)
    if last_4 and _misshapen(rows, ("last_4",), is_last_4):
        details.append(last_4)
    return details


def _line_27_details(session, answers: Mapping) -> list[str]:
    """Line 27's details under its Yes, each at most once (Ruling 4gii-10): its connection boxes
    when none is ticked (G7), then the rows' own (`_line_details`), then an EIN the form can't
    print (R-21), then a printable EIN that is the filer's own SSN or ITIN, which prints blank and
    is named in fixed words, never its digits (G14)."""
    ticked = any(answers.get(key) == "yes" for key in PropertyAffairsAnswers.TICK_KEYS)
    details = [] if ticked else [AFFAIRS_DETAIL_L27_BOXES]
    details += _line_details(27, answers, PART_2)
    eins = [row["ein"] for row in _counted(answers.get("l27_rows")) if not _blank(row.get("ein"))]
    if any(not is_ein_shaped(ein) for ein in eins):
        details.append(AFFAIRS_DETAIL_L27_EIN)
    secrets = _secret_numbers(session)
    if secrets and any(is_ein_shaped(ein) and not printed_ein(ein, secrets) for ein in eins):
        details.append(AFFAIRS_DETAIL_L27_EIN_SAME)
    return details


def _part_gaps(session, part: AffairsPart) -> list:
    """Every gap a part's step leaves, in PD §4.1's order: the gates in line order, then each
    line's details under its Yes, then each text too long for its box in line, row and cell
    order, each row numbered by its place among the counted rows, as the form prints it
    (DIG-560)."""
    # Imported here: the forms' measure imports most of the forms app
    from apps.forms.services.affairs_fit import too_long

    from .completion import Gap
    from .petition import DETAIL_TOO_LONG_ROW

    record = getattr(session, part.record_attr, None)
    answers = record.get_answers() if record else {}
    debt_nature = debt_nature_of(session)

    gaps = [Gap(message, part.step, Gap.GATE) for message in _gates(answers, debt_nature, part)]
    for line in part.lines:
        if _line_is_yes(line, answers, debt_nature):
            if line == 27:
                details = _line_27_details(session, answers)
            else:
                details = _line_details(line, answers, part)
            gaps += [
                Gap(message, part.step, Gap.DETAIL, forms=("form_107",)) for message in details
            ]

    refused = set(too_long(session, part))
    for list_name in rows_print(answers, debt_nature, part):
        for n, row in enumerate(_counted(answers.get(list_name)), start=1):
            for cell in measured_cells(list_name, row):
                value, key = row.get(cell), f"{list_name}.{cell}"
                if not isinstance(value, str):
                    continue
                text = value.strip() if (list_name, cell) in _TRIMMED else value
                if len(text) > CAPS[key] or (list_name, cell, n) in refused:
                    sentence = DETAIL_TOO_LONG_ROW.format(
                        label=CELL_LABELS[key],
                        noun=AFFAIRS_ROW_NOUNS[list_name],
                        n=n,
                        forms="Form 107",
                    )
                    gaps.append(Gap(sentence, part.step, Gap.DETAIL, forms=("form_107",)))
    return gaps


def affairs_step_gaps(session) -> list:
    """Every gap step 10 leaves on Form 107 lines 2 and 4-12 (`_part_gaps`)."""
    return _part_gaps(session, PART_1)


def property_affairs_step_gaps(session) -> list:
    """Every gap step 11 leaves on Form 107 lines 13-28 (`_part_gaps`, D§5.1-§5.2): no line has a
    branch like line 6's, so no gate goes stale; no state, ZIP or "Do you still have it?" is ever
    a detail (PF-2, FR-STATE, G8)."""
    return _part_gaps(session, PART_2)
