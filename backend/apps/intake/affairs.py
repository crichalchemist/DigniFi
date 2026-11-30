"""What step 10, The last few years, part 1, still leaves open on Form 107 lines 2 and 4-12
(forms step 4f-ii, PD §4.1).

A line left unanswered is a gate: Form 107 has no blank for its Yes or No, so Complete waits.
Line 6 asks one question for consumer debts and another for business debts or neither (Form 101
line 16), so it has no gate while line 16 is unanswered (P2), and an answer given to the other
question is a gate to answer again (B51). Everything else a Yes leaves open is a detail, which
Complete lets through: no row, a row missing a box the form asks (R-23), a date or an amount the
form can't read (it prints blank, B47), line 6's Other with no words (R-25), a last 4 that isn't
four digits (R-24), and a text too long for its box, named by its row's place in its list (R-26),
measured where that row prints (`affairs_fit.too_long`) or counted over its cap.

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
    branch_of,
    is_counted_row,
    is_last_4,
    is_mm_dd_yyyy,
    is_plain_amount,
)

from .models import AFFAIRS_AMOUNT_CELLS, AFFAIRS_DATE_CELLS, FinancialAffairsAnswers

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
}

# The boxes each row needs, exactly those OC's "Each … needs …" sentences name (R-23); each inner
# tuple is "any one of". The reasons, the addresses on lines 6-11 and every amount still owed are
# not required.
_L5_REQUIRED = (("source",), ("amount",))
_PAYMENT_REQUIRED = (("name",), ("date_1", "date_2", "date_3"), ("paid",))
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
}

# Each line step 10 asks, in the form's order, with its gate, its lists and its "add one" detail.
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
}
# A line whose rows tick Other beside words of their own, and one whose rows give a last 4
_OTHER_OF_LINE = {6: AFFAIRS_DETAIL_L6_OTHER}
_LAST_4_OF_LINE = {11: AFFAIRS_DETAIL_L11_LAST_4}
# Every row list's cells, as its record stores them (the list names are disjoint)
_LIST_CELLS: dict[str, tuple[str, ...]] = {**FinancialAffairsAnswers.LIST_CELLS}

# The line-keyed tables above are one table each, since no line is asked on two steps; a part
# names the record its step saves, the step, the lines it asks and each line's lists (R-16).
AffairsPart = namedtuple("AffairsPart", "record_attr step lines lists_of_line")
PART_1 = AffairsPart("financial_affairs", "last_few_years_1", _LINES, _LISTS_OF_LINE)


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
    ones (4f-ii-R9), line 6's other reason only beside its Other tick, as the sheet prints it
    (`answer_records._paid_for`)."""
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
            gaps += [
                Gap(message, part.step, Gap.DETAIL, forms=("form_107",))
                for message in _line_details(line, answers, part)
            ]

    refused = set(too_long(session, part))
    for list_name in rows_print(answers, debt_nature, part):
        for n, row in enumerate(_counted(answers.get(list_name)), start=1):
            for cell in measured_cells(list_name, row):
                value, key = row.get(cell), f"{list_name}.{cell}"
                if not isinstance(value, str):
                    continue
                if len(value) > CAPS[key] or (list_name, cell, n) in refused:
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
