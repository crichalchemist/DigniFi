"""A bill's creditor, amount, account number and kind, from its text. Pure."""

import re

from .labels import INVALID, inline_values, labelled_values
from .money import VALUE_TOKEN

# The only labels an amount may come from. Previous balance, minimum payment, past due,
# credit limit and available credit are never the amount.
AMOUNT_LABEL = re.compile(
    r"(?:total\s+amount\s+due|amount\s+due|balance\s+due|new\s+balance|"
    r"current\s+balance|pay\s+this\s+amount|total\s+due)(?![a-z])",
    re.IGNORECASE,
)
ACCOUNT_LABEL = re.compile(
    r"(?:account\s*(?:number|no\.?|#)|acct\.?\s*(?:number|no\.?|#)?)\s*[:#]?\s*"
    r"([A-Za-z*Xx\d][A-Za-z*Xx\d -]{2,}[\dA-Za-z])",
    re.IGNORECASE,
)
# One group of an account number: digits, X or * (a masked digit) and dashes.
_NUMBER_GROUP = re.compile(r"[\dXx*-]*[\dXx*][\dXx*-]*")


def account_number_in(line: str) -> str:
    """The account number beside a label on this line, or "" when there is none.

    Only number-shaped groups are taken, joined by single spaces, up to the first word:
    OCR and opendataloader run the next label on with one space ("4417 Due Date 01/15"),
    so a word ends the number. A group mixing digits with other letters ("AB99") blanks
    the number rather than cut it short: a wrong last 4 looks right on the forms.
    """
    match = ACCOUNT_LABEL.search(line)
    if match is None:
        return ""
    groups: list[str] = []
    for word in line[match.start(1) :].split():
        word = word.rstrip(".,;:")
        if _NUMBER_GROUP.fullmatch(word):
            groups.append(word)
            continue
        if any(ch.isdigit() for ch in word) and any(ch.isalpha() for ch in word):
            return ""
        break
    number = " ".join(groups)
    return number if sum(ch.isdigit() for ch in number) >= 4 else ""


# A letterhead line that isn't the creditor's name.
_BOILERPLATE = re.compile(
    r"synthetic test document|statement|invoice|\bpage\b|remit|bill\s*to|\bbill\b|"
    r"customer|account|acct|mail\s+to|pay\s+to|due\s+date|\bdue\b|balance|amount|total|"
    r"minimum|payment\s+(?:due|amount)|due\s+date|period|:|www\.|\.com|@|p\.?\s?o\.?\s+box|"
    r"\blogo\b|\bimage\b|^\W*$|dear\b|please|questions|service\s+address|"
    r"\b(?:street|st|avenue|ave|road|rd|blvd|drive|dr|lane|ln|suite|ste|apt)\b\.?(?:\s|,|$)",
    re.IGNORECASE,
)
# Past this line the text is about the filer, not the creditor.
_RECIPIENT = re.compile(
    r"^\W*(?:bill(?:ed)?\s+to|ship\s+to|mail\s+to|prepared\s+for|customer|account\s+holder|"
    r"patient\s+name|name)\b",
    re.IGNORECASE,
)
_HEADER_LINES = 8

_NEVER_SECURED = re.compile(
    r"\b(?:auto|car|vehicle|truck|motorcycle|mortgage|home\s+loan|escrow|lien)\b", re.IGNORECASE
)
_KINDS = (
    (
        "medical",
        r"\b(?:hospital|medical|clinic|physicians?|radiology|laborator(?:y|ies)|patient|"
        r"surgical|pharmacy|health\s*care)\b",
    ),
    (
        "credit_card",
        r"\b(?:credit\s+card|visa|mastercard|credit\s+limit|available\s+credit|cardmember)\b",
    ),
    ("student_loan", r"\b(?:student\s+loan|student\s+aid|education\s+loan|tuition)\b"),
    (
        "utility",
        r"\b(?:electric|electricity|gas|water|sewer|utility|utilities|kwh|therms?|energy)\b",
    ),
)


_STREET = re.compile(r"^\s*(?:\d+\s+\S|p\.?\s?o\.?\s+box\b)", re.IGNORECASE)
_CITY_LINE = re.compile(r",\s*[A-Za-z]{2}\s+\d{5}(?:-\d{4})?\s*$")
_MARKER = re.compile(r"synthetic test document|\blogo\b|\bimage\b", re.IGNORECASE)


def _address_follows(lines: list[str]) -> bool:
    return bool(lines) and (
        bool(_STREET.match(lines[0])) or any(_CITY_LINE.search(line) for line in lines[:2])
    )


def _creditor_name(text: str) -> str:
    rows = [row.strip() for row in text.splitlines() if row.strip()]
    skipped = False  # a statement line came first, so a name beside an address is the filer's
    for seen, line in enumerate(rows, start=1):
        if seen > _HEADER_LINES:
            break
        if _RECIPIENT.match(line):
            break
        if _BOILERPLATE.search(line) or VALUE_TOKEN.search(line):
            skipped = skipped or not _MARKER.search(line)
            continue
        if sum(ch.isalpha() for ch in line) < 3:
            continue
        if skipped and _address_follows(rows[seen : seen + 3]):
            break  # an unlabelled recipient block
        return re.split(r"\s{2,}|\|", line)[0].strip()
    return ""


def _amount(text: str) -> str | None:
    values = labelled_values(text, AMOUNT_LABEL)
    if not values:
        return None
    # A label later on a line is never the amount, but one that disagrees blanks it.
    checked = values + inline_values(text, AMOUNT_LABEL)
    if INVALID in checked or len(set(checked)) > 1:
        return None
    return f"{values[0]:.2f}"


def _account_number(text: str) -> str:
    for line in text.splitlines():
        number = account_number_in(line)
        if number:
            return number
    return ""


def creditor_type(text: str) -> str:
    """medical, credit_card, utility or student_loan, else other. Never auto_loan or
    mortgage; wording about a car or a home keeps the bill at other."""
    if _NEVER_SECURED.search(text):
        return "other"
    for kind, pattern in _KINDS:
        if re.search(pattern, text, re.IGNORECASE):
            return kind
    return "other"


def read_bill(text: str) -> dict:
    fields = {
        "creditor_name": _creditor_name(text),
        "account_number": _account_number(text),
        "creditor_type": creditor_type(text),
    }
    amount = _amount(text)
    if amount is not None:
        fields["amount_owed"] = amount
    return fields
