"""A credit report's accounts. An account is emitted only when its block parses fully."""

import re

from .bill import ACCOUNT_LABEL, account_number_in
from .labels import INVALID, labelled_values

_CREDITOR = re.compile(r"^\s*(?:creditor|account\s+name|company|lender)\s*:\s*(.*)$", re.IGNORECASE)
# "Balance" alone, never high, original or past-due balances.
_BALANCE = re.compile(
    r"(?:current\s+balance|balance\s+owed|account\s+balance|balance(?!\s+date))(?![a-z])",
    re.IGNORECASE,
)
_STATUS = re.compile(r"^\s*(?:account\s+)?status\s*:\s*(.*)$", re.IGNORECASE)
_TYPE = re.compile(r"^\s*(?:account\s+type|type)\s*:\s*(.*)$", re.IGNORECASE)
_BLOCK_SIGNS = re.compile(
    r"^\s*(?:creditor|account\s+name|company|lender|account\s+type|account\s+status|"
    r"balance|current\s+balance|account\s*(?:number|no|#))\b",
    re.IGNORECASE | re.MULTILINE,
)
_STATUSES = (
    ("in_collections", r"collection"),
    ("charged_off", r"charge[d-]?\s*off"),
    ("delinquent", r"delinquent|past\s+due"),
    ("closed", r"closed"),
    ("open", r"open|current"),
)
_TYPES = (
    ("credit_card", r"credit\s+card|revolving"),
    ("student_loan", r"student"),
    ("medical", r"medical"),
    ("personal_loan", r"personal"),
)


def _blocks(text: str) -> list[str]:
    """Blank-line chunks, split again at every creditor line. Lines above a creditor line
    are never its own: a balance cut off from its creditor by a blank line must not be
    given to the next one, so it stays a block with no creditor, which is dropped."""
    units: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            if current:
                units.append(current)
            current = []
            continue
        if _CREDITOR.match(line) and current:
            units.append(current)
            current = []
        current.append(line)
    if current:
        units.append(current)
    return ["\n".join(unit) for unit in units if _BLOCK_SIGNS.search("\n".join(unit))]


def _first(block: str, pattern: re.Pattern) -> str:
    for line in block.splitlines():
        match = pattern.match(line)
        if match is not None:
            return re.split(r"\s{2,}|\|", match.group(1))[0].strip()
    return ""


def _mapped(value: str, table) -> str | None:
    for name, pattern in table:
        if re.search(pattern, value, re.IGNORECASE):
            return name
    return None


_KNOWN_LABEL = re.compile(
    r"^\s*(?:creditor|account\s+name|company|lender|account\s*(?:number|no\.?|#)|acct\.?|"
    r"account\s+type|type|account\s+status|status|current\s+balance|balance\s+owed|"
    r"account\s+balance|balance|high\s+balance|credit\s+limit|limit|date\s+opened|opened|"
    r"date\s+closed|closed|last\s+reported|reported|monthly\s+payment|payment|past\s+due|"
    r"amount\s+past\s+due|terms|responsibility|original\s+(?:amount|balance)|"
    r"payment\s+status|date\s+reported|scheduled\s+payment|payment\s+amount|"
    r"original\s+creditor|remarks|comments|account\s+owner|last\s+payment|loan\s+type|"
    r"pay\s+status|worst\s+delinquency|months\s+reviewed|balance\s+date|"
    r"account\s+condition|account\s+designator|open\s+date|date\s+updated|contact|"
    r"phone|address|date\s+of\s+last\s+activity|date\s+of\s+last\s+payment|"
    r"date\s+of\s+first\s+delinquency)\s*(?:[:#]|$)",
    re.IGNORECASE,
)
_ANY_LABEL = re.compile(r"^\s*[A-Za-z0-9#.]+(?:\s+[A-Za-z0-9#.]+)*\s*:\s*\S")


def _merged(block: str) -> bool:
    """A block that is probably two accounts run together: a label no list knows (a
    garbled "Creditor:"), or two account numbers or statuses."""
    lines = block.splitlines()
    if any(_ANY_LABEL.match(line) and not _KNOWN_LABEL.match(line) for line in lines):
        return True
    numbers = sum(1 for line in lines if ACCOUNT_LABEL.search(line))
    return numbers > 1 or sum(1 for line in lines if _STATUS.match(line)) > 1


def _tradeline(block: str) -> dict | None:
    if _merged(block):
        return None
    name = _first(block, _CREDITOR)
    if sum(ch.isalpha() for ch in name) < 2:
        return None
    balances = labelled_values(block, _BALANCE)
    if len(balances) != 1 or balances[0] is INVALID:
        return None
    line = {"creditor_name": name, "amount_owed": f"{balances[0]:.2f}"}
    for raw in block.splitlines():
        number = account_number_in(raw)
        if number:
            line["account_number"] = number
            break
    # Never auto_loan or mortgage: a secured kind stays unnamed.
    kind = _mapped(_first(block, _TYPE), _TYPES)
    if kind:
        line["account_type"] = kind
    status = _mapped(_first(block, _STATUS), _STATUSES)
    if status:
        line["account_status"] = status
    return line


def read_credit_report(text: str) -> tuple[dict, bool]:
    lines = []
    incomplete = False
    for block in _blocks(text):
        line = _tradeline(block)
        if line is None:
            incomplete = True
        else:
            lines.append(line)
    return {"tradelines": lines}, incomplete
