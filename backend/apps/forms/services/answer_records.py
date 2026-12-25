"""
The answers records the step 4 namespaces read (spec §7, §14.2).

`petition.`, `schedule_i.` and `affairs.` each name a key of one record's
`get_answers()`. Forms step 4a registers the namespaces with nothing bound and no record
behind them, so a session without the record reads blank (a scalar) or empty (a row list):
never 0.00 and never a default, since blank means the filer has not answered.
"""

import re
from collections.abc import Callable, Mapping
from datetime import datetime
from decimal import Decimal

ANSWER_NAMESPACES = ("petition.", "schedule_i.", "affairs.")

# The session's related name for each record. `affairs.` is by line: Form 107's lines 1 to 12
# are the financial affairs record's, 13 to 28 the property affairs record's (§7.4).
RECORD_OF_NAMESPACE = {
    "petition.": "petition_answers",
    "schedule_i.": "schedule_i_answers",
}

# No leading zero: `l05_` is not how §7.4 spells line 5.
_AFFAIRS_LINE = re.compile(r"l([1-9]\d*)_")

# Every key of PetitionAnswers (§7.1) with the wizard step that asks it.
PETITION_STEP_OF_KEY = {
    **dict.fromkeys(
        (
            "name_suffix",
            "other_names_answer",
            "itin_answer",
            "itin",
            "other_ssn_answer",
            "other_ssn",
            "ein",
            "mailing_answer",
            "mailing_street",
            "mailing_po_box",
            "mailing_city",
            "mailing_state",
            "mailing_zip",
            "venue_choice",
            "venue_reason",
            "prior_bankruptcy_answer",
            "pending_case_answer",
            "sole_proprietor_answer",
            "business_name",
            "business_street",
            "business_city",
            "business_state",
            "business_zip",
            "business_kind",
            "other_names",
            "other_business_names",
            "prior_cases",
            "pending_cases",
        ),
        "debtor_info",
    ),
    **dict.fromkeys(
        (
            "hazard_answer",
            "hazard_what",
            "hazard_why",
            "hazard_street",
            "hazard_city",
            "hazard_state",
            "hazard_zip",
        ),
        "assets",
    ),
    **dict.fromkeys(
        (
            "debt_nature",
            "debt_nature_text",
            "disabled_veteran",
            "debts_on_duty",
            "reservist",
            "called_to_duty",
            "duty_category",
            "duty_released_on",
            "duty_ended_on",
        ),
        "debts",
    ),
    **dict.fromkeys(
        (
            "rents_residence",
            "eviction_judgment",
            "landlord_name",
            "landlord_street",
            "landlord_city",
            "landlord_state",
            "landlord_zip",
        ),
        "contracts",
    ),
    **dict.fromkeys(
        (
            "credit_counseling",
            "exigent_text",
            "not_required_reason",
            "aware_consequences",
            "aware_fraud",
            "paid_preparer",
            "preparer_name",
            "upl_acknowledged",
        ),
        "review",
    ),
}

# Form 101A's landlord block (4b2-R2): the one pair of answers that puts the form in the packet
# is a rent Yes and an eviction Yes, never the eviction answer alone (a rent No keeps a stale one).
LANDLORD_KEYS = (
    "landlord_name",
    "landlord_street",
    "landlord_city",
    "landlord_state",
    "landlord_zip",
)


def evicted_renter(answers: dict) -> bool:
    return answers.get("rents_residence") == "yes" and answers.get("eviction_judgment") == "yes"


def landlord_missing(answers: dict) -> bool:
    """True only under the pair, when any landlord key is not a non-blank string."""
    if not evicted_renter(answers):
        return False
    return any(
        not (isinstance(answers.get(key), str) and answers[key].strip()) for key in LANDLORD_KEYS
    )


def is_nine_digits(value) -> bool:
    # 0-9 only: \d would also count other scripts' digits, which the forms' font can't print
    return isinstance(value, str) and len(re.sub(r"[^0-9]", "", value)) == 9


def is_itin(value) -> bool:
    """An ITIN is nine digits whose first digit is 9 (PF2-U2)."""
    return is_nine_digits(value) and re.sub(r"[^0-9]", "", value)[0] == "9"


def _secret_numbers(session) -> frozenset[str]:
    """
    The filer's own nine-digit numbers, as ASCII digits: the SSN, and Form 101's ITIN and other
    SSN (G14, R-49). Line 27's EIN prints blank when it is one of them. A missing record, or a
    value that isn't nine digits, adds nothing; the set never leaves the forms' and gaps' checks.
    """
    debtor = getattr(session, "debtor_info", None)
    petition = getattr(session, "petition_answers", None)
    answers = petition.get_answers() if petition is not None else {}
    typed = (getattr(debtor, "ssn", None), answers.get("itin"), answers.get("other_ssn"))
    return frozenset(re.sub(r"[^0-9]", "", value) for value in typed if is_nine_digits(value))


def is_ein_shaped(value: object) -> bool:
    """Form 107 line 27's EIN: nine ASCII digits, typed bare or as the step's NN-NNNNNNN (R-21).
    Form 101's EIN keeps `is_nine_digits`."""
    return isinstance(value, str) and re.fullmatch(r"[0-9]{2}-?[0-9]{7}", value) is not None


def is_mm_dd_yyyy(value) -> bool:
    """
    ASCII digits only, as the browser reads a date: Python's `\\d` and `strptime`'s `%Y` also
    take other scripts' digits, which the form would print (DIG-561).
    """
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", value):
        return False
    try:
        datetime.strptime(value, "%m/%d/%Y")
    except ValueError:
        return False
    return True


def branch_of(debt_nature: str | None) -> str | None:
    """Form 107 line 6's branch from Form 101 line 16: "consumer" for consumer debts, "other"
    for business debts or neither, None while line 16 holds no answer."""
    if debt_nature == "consumer":
        return "consumer"
    if debt_nature in ("business", "neither"):
        return "other"
    return None


def is_plain_amount(value) -> bool:
    """An amount Form 107 prints: ASCII digits with at most two places, under $10,000,000,000
    (the Schedule I rule). Any other is stored as typed and prints blank (B47, R-12)."""
    return (
        isinstance(value, str)
        and re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", value) is not None
        and Decimal(value) < 10**10
    )


def is_counted_row(row: object) -> bool:
    """A row the filer gave something in: some cell other than the browser's own `_` keys
    holds a string with more than spaces (DIG-560). A row holding only a tick or only a
    picked debt id counts; one that isn't an object never does. Printing, sheets, check29,
    the gaps and both too-long numberings read only these rows."""
    return isinstance(row, Mapping) and any(
        not cell.startswith("_") and isinstance(value, str) and bool(value.strip())
        for cell, value in row.items()
    )


def is_last_4(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9]{4}", value) is not None


# Form 107's row cells as its two records store them (D§3): lines 1 to 12 as FinancialAffairsAnswers
# does, then lines 13 to 28 as PropertyAffairsAnswers does, copied here so this module imports no
# model; test_affairs_cells.py pins the table to the two records.
_PAYMENT_CELLS = (
    "debt_id",
    "name",
    "street",
    "street_2",
    "city",
    "state",
    "zip",
    "date_1",
    "date_2",
    "date_3",
    "paid",
    "owed",
)
_L5_CELLS = ("source", "amount")
_ADDRESS_CELLS = ("street", "street_2", "city", "state", "zip")
_ACCESS_CELLS = (
    "access_name",
    "access_street",
    "access_city",
    "access_state",
    "access_zip",
    "contents",
    "still_have",
)
_STORAGE_CELLS = (
    "site_name",
    "site_street",
    "site_street_2",
    "site_city",
    "site_state",
    "site_zip",
    "unit_name",
    "unit_street",
    "unit_city",
    "unit_state",
    "unit_zip",
    "law",
    "date",
)
AFFAIRS_LIST_CELLS: dict[str, tuple[str, ...]] = {
    "l2_rows": ("street", "street_2", "city", "state", "zip", "from", "to"),
    "l5_current_rows": _L5_CELLS,
    "l5_last_rows": _L5_CELLS,
    "l5_prior_rows": _L5_CELLS,
    "l6_rows": (
        *_PAYMENT_CELLS,
        "mortgage",
        "car",
        "credit_card",
        "loan",
        "vendors",
        "other",
        "other_text",
    ),
    "l7_rows": (*_PAYMENT_CELLS, "reason"),
    "l8_rows": (*_PAYMENT_CELLS, "reason"),
    "l9_rows": (
        "case_title",
        "case_number",
        "nature",
        "court_name",
        "court_street",
        "court_city",
        "court_state",
        "court_zip",
        "status",
    ),
    "l10_rows": (
        "name",
        "street",
        "street_2",
        "city",
        "state",
        "zip",
        "property",
        "date",
        "value",
        "repossessed",
        "foreclosed",
        "garnished",
        "attached",
    ),
    "l11_rows": (
        "name",
        "street",
        "street_2",
        "city",
        "state",
        "zip",
        "action",
        "date",
        "amount",
        "last_4",
    ),
    "l12_statement": ("text",),
    "l13_rows": (
        "description",
        "name",
        *_ADDRESS_CELLS,
        "relationship",
        "date_1",
        "value_1",
        "date_2",
        "value_2",
    ),
    "l14_rows": (
        "description",
        "name",
        *_ADDRESS_CELLS,
        "date_1",
        "value_1",
        "date_2",
        "value_2",
    ),
    "l15_rows": ("description", "insurance", "date", "value"),
    "l16_rows": (
        "name",
        *_ADDRESS_CELLS,
        "email",
        "description",
        "date_1",
        "amount_1",
        "date_2",
        "amount_2",
        "payer",
    ),
    "l17_rows": (
        "name",
        *_ADDRESS_CELLS,
        "description",
        "date_1",
        "amount_1",
        "date_2",
        "amount_2",
    ),
    "l18_rows": (
        "name",
        *_ADDRESS_CELLS,
        "relationship",
        "description",
        "exchange",
        "date",
    ),
    "l19_rows": ("trust", "description", "date"),
    "l20_rows": (
        "name",
        *_ADDRESS_CELLS,
        "last_4",
        "checking",
        "savings",
        "money_market",
        "brokerage",
        "other",
        "other_text",
        "date",
        "balance",
    ),
    "l21_rows": ("name", *_ADDRESS_CELLS, *_ACCESS_CELLS),
    "l22_rows": ("name", *_ADDRESS_CELLS, *_ACCESS_CELLS),
    "l23_rows": (
        "name",
        *_ADDRESS_CELLS,
        "where_street",
        "where_street_2",
        "where_city",
        "where_state",
        "where_zip",
        "description",
        "value",
    ),
    "l24_rows": _STORAGE_CELLS,
    "l25_rows": _STORAGE_CELLS,
    "l26_rows": (
        "case_title",
        "case_number",
        "nature",
        "court_name",
        "court_street",
        "court_city",
        "court_state",
        "court_zip",
        "status",
    ),
    "l27_rows": (
        "name",
        *_ADDRESS_CELLS,
        "nature",
        "ein",
        "accountant",
        "from",
        "to",
    ),
    "l28_rows": ("name", *_ADDRESS_CELLS, "date"),
}
# The cells a sheet column prints that no row stores: each is composed from the row's own (D§5.2).
AFFAIRS_COMPUTED_CELLS: dict[str, tuple[str, ...]] = {
    "l2_rows": ("address",),
    "l6_rows": ("name_and_address", "dates", "paid_for", "other_words"),
    "l7_rows": ("name_and_address", "dates"),
    "l8_rows": ("name_and_address", "dates"),
    "l9_rows": ("court", "case_title_1", "case_title_2"),
    "l10_rows": ("name_and_address", "what_happened"),
    "l11_rows": ("name_and_address",),
    "l13_rows": ("name_and_address", "dates", "values"),
    "l14_rows": ("name_and_address", "dates", "values"),
    "l16_rows": ("name_and_address", "dates", "amounts"),
    "l17_rows": ("name_and_address", "dates", "amounts"),
    "l18_rows": ("name_and_address",),
    "l19_rows": ("trust_1", "trust_2"),
    "l20_rows": ("name_and_address", "kinds", "other_words"),
    "l21_rows": ("name_and_address", "access_name_and_address"),
    "l22_rows": ("name_and_address", "access_name_and_address"),
    "l23_rows": ("name_and_address", "where_address"),
    "l24_rows": ("site_name_and_address", "unit_name_and_address"),
    "l25_rows": ("site_name_and_address", "unit_name_and_address"),
    "l26_rows": (
        "court",
        "case_title_1",
        "case_title_2",
        "status_pending",
        "status_on_appeal",
        "status_concluded",
        "status_words",
    ),
    "l27_rows": ("name_and_address", "dates_existed"),
    "l28_rows": ("name_and_address",),
}
# The cells that print a dollar amount: the only ones a group's total box may add (R14).
AFFAIRS_MONEY_CELLS = frozenset(
    {"paid", "owed", "amount", "value", "value_1", "value_2", "amount_1", "amount_2", "balance"}
)
_TICK_CELLS = frozenset(
    {
        "mortgage",
        "car",
        "credit_card",
        "loan",
        "vendors",
        "other",
        "repossessed",
        "foreclosed",
        "garnished",
        "attached",
        "checking",
        "savings",
        "money_market",
        "brokerage",
    }
)
_DATE_CELLS = frozenset({"from", "to", "date_1", "date_2", "date_3", "date"})
_STATUSES = ("pending", "on_appeal", "concluded")
# A yes/no cell prints the filer's own "yes" or "no" (R-23), and an EIN only as nine digits (R-21).
_YES_NO_CELLS = frozenset({"still_have"})
_EIN_CELLS = frozenset({"ein"})
# The words Form 107 prints beside line 6's and line 10's boxes (the index's option_text), in the
# form's order; test_affairs_cells.py pins each to the template.
PAID_FOR_WORDS: dict[str, str] = {
    "mortgage": "Mortgage",
    "car": "Car",
    "credit_card": "Credit card",
    "loan": "Loan repayment",
    "vendors": "Suppliers or vendors",
    "other": "Other",
}
WHAT_HAPPENED_WORDS: dict[str, str] = {
    "repossessed": "Property was repossessed.",
    "foreclosed": "Property was foreclosed.",
    "garnished": "Property was garnished.",
    "attached": "Property was attached, seized, or levied.",
}
# The words Form 107 prints beside line 20's boxes, in the form's order; test_answer_records.py
# pins each to its own box's state (R-22).
KIND_WORDS: dict[str, str] = {
    "checking": "Checking",
    "savings": "Savings",
    "money_market": "Money market",
    "brokerage": "Brokerage",
    "other": "Other",
}
# The words Form 107 prints beside line 26's status boxes (page 11), in the form's order. The
# sheet's status column covers the three boxes, so no slot's option_text reaches it and it prints
# these; test_answer_records.py pins each to its own box's state.
STATUS_WORDS: dict[str, str] = {
    "pending": "Pending",
    "on_appeal": "On appeal",
    "concluded": "Concluded",
}
_FORM_107 = "b_107_0425-form.pdf"
# Each list's text that splits across two boxes, and the first box it splits at (R-11): line 26's
# title box is not line 9's size, so each list measures its own.
_SPLIT_BOX: dict[str, tuple[str, str]] = {
    "l9_rows": ("case_title", "Case title1 9a"),
    "l19_rows": ("trust", "Name of trust1 19"),
    "l26_rows": ("case_title", "Case title1 26"),
}
# Each list that gives each date beside its own value or amount. A sheet prints its dates and its
# amounts in two columns, so each pair takes one line in both, a blank half a blank line, and a
# date never reads as another pair's.
_PAIRS: dict[str, tuple[tuple[str, str], ...]] = {
    "l13_rows": (("date_1", "value_1"), ("date_2", "value_2")),
    "l14_rows": (("date_1", "value_1"), ("date_2", "value_2")),
    "l16_rows": (("date_1", "amount_1"), ("date_2", "amount_2")),
    "l17_rows": (("date_1", "amount_1"), ("date_2", "amount_2")),
}


# The petition record's row lists whose `filed_on` prints only as a real MM/DD/YYYY date (PF2-2).
_DATED_ROW_LISTS = ("prior_cases", "pending_cases")
# The petition record's dates that print only as a real MM/DD/YYYY date (4d-R9).
_DATED_KEYS = ("duty_released_on", "duty_ended_on")


def _unrecognized(binding: str) -> ValueError:
    return ValueError(f"unrecognized binding: {binding!r}")


def _namespace(binding: str) -> str:
    """The answer namespace a binding starts with; a binding outside the three is unrecognized."""
    for prefix in ANSWER_NAMESPACES:
        if binding.startswith(prefix):
            return prefix
    raise _unrecognized(binding)


def _affairs_line(binding: str) -> int:
    """The Form 107 line an `affairs.` key names by its `l<n>_` prefix, 1 to 28."""
    match = _AFFAIRS_LINE.match(binding[len("affairs.") :])
    if match is None or not 1 <= int(match[1]) <= 28:
        raise _unrecognized(binding)
    return int(match[1])


def _text(value) -> str:
    """A stored value as text: null and structure are blank, a typed 0 or False is not."""
    return "" if value is None or isinstance(value, dict | list) else str(value)


def _tick(cell: str) -> Callable[[dict], str]:
    """A box the filer ticked prints through its slot's {"true": state}; anything else is blank."""
    return lambda row: "true" if row.get(cell) == "yes" else ""


def _amount(cell: str) -> Callable[[dict], str]:
    """To the cent when typed as a plain amount ("0" prints 0.00); malformed or blank is blank."""

    def printer(row: dict) -> str:
        value = row.get(cell)
        return str(Decimal(value).quantize(Decimal("0.01"))) if is_plain_amount(value) else ""

    return printer


def _date(cell: str) -> Callable[[dict], str]:
    """Only a real MM/DD/YYYY date; the stored value stays as typed (R-12)."""

    def printer(row: dict) -> str:
        value = row.get(cell)
        return value if is_mm_dd_yyyy(value) else ""

    return printer


def _last_4(cell: str) -> Callable[[dict], str]:
    def printer(row: dict) -> str:
        value = row.get(cell)
        return value if is_last_4(value) else ""

    return printer


def _status(cell: str) -> Callable[[dict], str]:
    def printer(row: dict) -> str:
        value = row.get(cell)
        return value if isinstance(value, str) and value in _STATUSES else ""

    return printer


def _yes_no(cell: str) -> Callable[[dict], str]:
    """The filer's own "yes" or "no"; anything else, an absent answer included, is blank."""

    def printer(row: dict) -> str:
        value = row.get(cell)
        return value if value in ("yes", "no") else ""

    return printer


def printed_ein(value: object, secret_numbers: frozenset[str] = frozenset()) -> str:
    """What line 27's EIN prints: nine digits, the step's dash removed; blank when it isn't
    EIN-shaped (R-21) or is one of the filer's own numbers (G14). The one rule the printer and
    the gaps share."""
    if not is_ein_shaped(value):
        return ""
    digits = value.replace("-", "")
    return "" if digits in secret_numbers else digits


def _ein(cell: str) -> Callable[[dict], str]:
    """Nine digits, the step's dash removed, only when EIN-shaped; any other is blank (R-21)."""

    def printer(row: dict) -> str:
        return printed_ein(row.get(cell))

    return printer


def _stored(cell: str) -> Callable[[dict], str]:
    return lambda row: _text(row.get(cell))


def _printer(cell: str) -> Callable[[dict], str]:
    """A stored cell's printer, by the kind of answer it holds."""
    if cell in _TICK_CELLS:
        return _tick(cell)
    if cell in AFFAIRS_MONEY_CELLS:
        return _amount(cell)
    if cell in _DATE_CELLS:
        return _date(cell)
    if cell in _YES_NO_CELLS:
        return _yes_no(cell)
    if cell in _EIN_CELLS:
        return _ein(cell)
    if cell == "last_4":
        return _last_4(cell)
    if cell == "status":
        return _status(cell)
    return _stored(cell)


def _part(row: dict, cell: str) -> str:
    """One part of a composed cell: as stored, its edge spaces trimmed; blank skips it."""
    return _text(row.get(cell)).strip()


def _joined(*parts: str) -> str:
    return ", ".join(part for part in parts if part)


def _city_line(row: dict, city: str, state: str, zip_code: str) -> str:
    """The "City, ST ZIP" line from the parts given, as fill_resolver._entry_text builds it."""
    line = _joined(_part(row, city), _part(row, state))
    return " ".join(part for part in (line, _part(row, zip_code)) if part)


def _address(row: dict) -> str:
    return _joined(
        _part(row, "street"), _part(row, "street_2"), _city_line(row, "city", "state", "zip")
    )


def _party(name_cell: str | None, prefix: str) -> Callable[[dict], str]:
    """A name and address block whose cells share a prefix (R-12): the name when the block has
    one, then the street, street 2 and "City, ST ZIP" line, from the parts given."""

    def printer(row: dict) -> str:
        # access_ (lines 21-22) and unit_ (lines 24-25) store no street 2: that read is "" (PF-20).
        return _joined(
            _part(row, name_cell) if name_cell else "",
            _part(row, f"{prefix}street"),
            _part(row, f"{prefix}street_2"),
            _city_line(row, f"{prefix}city", f"{prefix}state", f"{prefix}zip"),
        )

    return printer


_name_and_address = _party("name", "")


def _court(row: dict) -> str:
    return _joined(
        _part(row, "court_name"),
        _part(row, "court_street"),
        _city_line(row, "court_city", "court_state", "court_zip"),
    )


def _dates(row: dict) -> str:
    return _joined(*(_date(cell)(row) for cell in ("date_1", "date_2", "date_3")))


def _paired(list_name: str, half: int) -> Callable[[dict], str]:
    """One column of a list's date and amount pairs (_PAIRS), the dates' (0) or the amounts' (1):
    a line for each pair either of whose halves prints, holding this half as it prints, blank
    included. A pair that prints nothing takes no line, and a blank last line is dropped."""
    pairs = [(_date(date), _amount(amount)) for date, amount in _PAIRS[list_name]]

    def printer(row: dict) -> str:
        printed = [(date(row), amount(row)) for date, amount in pairs]
        return "\n".join(pair[half] for pair in printed if any(pair)).rstrip("\n")

    return printer


def _ticked_words(words: dict[str, str]) -> Callable[[dict], str]:
    """The form's words for each ticked box in its order; Other with the filer's words (R-8)."""

    def printer(row: dict) -> str:
        printed = []
        for cell, word in words.items():
            if row.get(cell) != "yes":
                continue
            other_text = _other_words(row) if cell == "other" else ""
            printed.append(f"{word}: {other_text}" if other_text else word)
        return ", ".join(printed)

    return printer


_paid_for = _ticked_words(PAID_FOR_WORDS)
_kinds = _ticked_words(KIND_WORDS)


def _other_words(row: dict) -> str:
    """The filer's words beside a ticked Other, as `_paid_for` prints them; none beside an
    unticked one (T4-OTHER)."""
    return _part(row, "other_text") if row.get("other") == "yes" else ""


def _what_happened(row: dict) -> str:
    # Each of the form's sentences ends in its own period, so they join with a space (R-8).
    return " ".join(word for cell, word in WHAT_HAPPENED_WORDS.items() if row.get(cell) == "yes")


def _dates_existed(row: dict) -> str:
    """Line 27's "From" and "To" (the form's words, page 11), each only beside a date it prints."""
    start, end = _date("from")(row), _date("to")(row)
    return _joined(f"From {start}" if start else "", f"To {end}" if end else "")


def _status_is(status: str) -> Callable[[dict], str]:
    """Line 26's box for one status: ticked only when the row's status is that one."""
    return lambda row: "true" if row.get("status") == status else ""


def _status_words(row: dict) -> str:
    """Line 26's status in the form's words (STATUS_WORDS); blank for one the form doesn't offer."""
    status = row.get("status")
    return STATUS_WORDS.get(status, "") if isinstance(status, str) else ""


def _split_half(list_name: str, index: int) -> Callable[[dict], str]:
    """A list's split text across its two boxes (_SPLIT_BOX): the first takes the whole leading
    words that fit it, the second the rest (R-15, R-11)."""
    cell, box = _SPLIT_BOX[list_name]

    def printer(row: dict) -> str:
        # Imported here: this module stays a leaf, and explain_split measures through the filler.
        from apps.forms.services.explain_split import split_at_box

        text = _text(row.get(cell))
        return split_at_box(text, _FORM_107, box)[index] if text else ""

    return printer


_COMPUTED_PRINTERS: dict[str, Callable[[dict], str]] = {
    "address": _address,
    "name_and_address": _name_and_address,
    "court": _court,
    "dates": _dates,
    "paid_for": _paid_for,
    "other_words": _other_words,
    "what_happened": _what_happened,
    "kinds": _kinds,
    "access_name_and_address": _party("access_name", "access_"),
    "where_address": _party(None, "where_"),
    "site_name_and_address": _party("site_name", "site_"),
    "unit_name_and_address": _party("unit_name", "unit_"),
    "dates_existed": _dates_existed,
    "status_pending": _status_is("pending"),
    "status_on_appeal": _status_is("on_appeal"),
    "status_concluded": _status_is("concluded"),
    "status_words": _status_words,
}


def _computed(list_name: str, cell: str) -> Callable[[dict], str]:
    """A computed cell's printer: a list's split halves measure at its own box, a paired list's
    dates and amounts print a pair a line (_PAIRS), and every other composed cell prints the same
    on every list."""
    if list_name in _SPLIT_BOX:
        split = _SPLIT_BOX[list_name][0]
        if cell in (f"{split}_1", f"{split}_2"):
            return _split_half(list_name, int(cell[-1]) - 1)
    if list_name in _PAIRS and cell in ("dates", "values", "amounts"):
        return _paired(list_name, 0 if cell == "dates" else 1)
    return _COMPUTED_PRINTERS[cell]


# Each list's printer of one row, cell by cell, over every stored and computed cell (D§5.2).
AFFAIRS_CELLS: dict[str, dict[str, Callable[[dict], str]]] = {
    key: {
        **{cell: _printer(cell) for cell in cells},
        **{cell: _computed(key, cell) for cell in AFFAIRS_COMPUTED_CELLS.get(key, ())},
    }
    for key, cells in AFFAIRS_LIST_CELLS.items()
}


def affairs_statement(answers: dict) -> list[dict]:
    """Line 12's statement: its non-blank texts, only under line 12's Yes."""
    rows = answers.get("l12_statement")
    if answers.get("l12_answer") != "yes" or not isinstance(rows, list):
        return []
    return [
        {"text": row["text"]}
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("text"), str) and row["text"].strip()
    ]


def _stored_value(
    answers: dict, namespace: str, key: str, is_list: str, attr: str
) -> str | list[str]:
    """A key's stored text, or a row list's stored cells; a date the form can't read is blank."""
    if not is_list:
        value = _text(answers.get(key))
        if namespace == "petition." and key in _DATED_KEYS and value.strip():
            # A date the form can't read prints blank; the stored value stays as typed.
            return value if is_mm_dd_yyyy(value) else ""
        return value
    rows = answers.get(key)
    if not isinstance(rows, list):
        return []
    cells = [_text(row.get(attr)) if isinstance(row, dict) else "" for row in rows]
    if namespace == "petition." and key in _DATED_ROW_LISTS and attr == "filed_on":
        # A date the form can't read prints blank; the stored value stays as typed.
        cells = [c if not c.strip() or is_mm_dd_yyyy(c) else "" for c in cells]
    return cells


def record_value(session, binding: str) -> str | list[str]:
    """
    The value of an answers record's key: "<namespace>.<key>" is a str, "<namespace>.<key>[].<attr>"
    a list of str over a row list. Blank or [] when the session has no such record.
    """
    namespace = _namespace(binding)
    key, is_list, attr = binding[len(namespace) :].partition("[].")
    printed_rows = False
    if namespace == "affairs.":
        line = _affairs_line(binding)
        related = "financial_affairs" if line <= 12 else "property_affairs"
        # Every affairs row list prints through AFFAIRS_CELLS; a list or cell it doesn't know is
        # a defect, refused with or without a record (R-48, now on lines 13 to 28 too).
        printed_rows = bool(is_list)
        if printed_rows and attr not in AFFAIRS_CELLS.get(key, {}):
            raise _unrecognized(binding)
    else:
        related = RECORD_OF_NAMESPACE[namespace]
    record = getattr(session, related, None)
    if record is None:
        return [] if is_list else ""
    answers = record.get_answers()
    if printed_rows:
        if key == "l12_statement":
            return [row["text"] for row in affairs_statement(answers)]
        rows = answers.get(key)
        if not isinstance(rows, list):
            return []
        printer = AFFAIRS_CELLS[key][attr]
        # A blank row prints nowhere (DIG-560): only counted rows take a slot or a sheet row
        printed = [printer(row) for row in rows if is_counted_row(row)]
        if (key, attr) == ("l27_rows", "ein"):
            # The filer's own SSN or ITIN never prints as a business's EIN, on a slot or a
            # sheet; the stored value stays as typed (G14, R-49). The table's EIN printer knows
            # no session, so this is the only reader allowed to call it
            # (test_only_record_value_reads_the_ein_printer).
            secrets = _secret_numbers(session)
            printed = [printed_ein(value, secrets) for value in printed]
        return printed
    return _stored_value(answers, namespace, key, is_list, attr)


def record_step(binding: str) -> str:
    """The wizard step that asks a binding's key (a WIZARD_STEPS key)."""
    namespace = _namespace(binding)
    key = binding[len(namespace) :].partition("[].")[0]
    if namespace == "petition.":
        step = PETITION_STEP_OF_KEY.get(key)
        if step is None:
            raise _unrecognized(binding)
        return step
    if namespace == "schedule_i.":
        return "expense_info" if key.startswith("schedule_j_") else "income_info"
    return "last_few_years_1" if _affairs_line(binding) <= 12 else "last_few_years_2"
