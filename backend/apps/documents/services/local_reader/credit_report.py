"""A credit report's accounts. An account is emitted only when its block parses fully."""

import re

from .bill import ACCOUNT_LABEL, account_number_in
from .labels import INVALID, VALUE_START, labelled_values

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


_LABEL_NAMES = (
    "creditor",
    r"account\s+name",
    "company",
    "lender",
    r"account\s*(?:number|no\.?|#)",
    r"acct\.?",
    # "Acct No", "Acct. No.", "Acct number". A "#" after "Acct" is the separator
    # _NEXT_LABEL and _KNOWN_LABEL already read, so it is no part of the name.
    r"acct\.?\s*(?:no\.?|number)",
    r"account\s+type",
    "type",
    r"account\s+status",
    "status",
    r"current\s+balance",
    r"balance\s+owed",
    r"account\s+balance",
    "balance",
    r"high\s+balance",
    r"credit\s+limit",
    "limit",
    r"date\s+opened",
    "opened",
    r"date\s+closed",
    "closed",
    r"last\s+reported",
    "reported",
    r"monthly\s+payment",
    "payment",
    r"past\s+due",
    r"amount\s+past\s+due",
    "terms",
    "responsibility",
    r"original\s+(?:amount|balance)",
    r"payment\s+status",
    r"date\s+reported",
    r"scheduled\s+payment",
    r"payment\s+amount",
    r"original\s+creditor",
    "remarks",
    "comments",
    r"account\s+owner",
    r"last\s+payment",
    r"loan\s+type",
    r"pay\s+status",
    r"worst\s+delinquency",
    r"months\s+reviewed",
    r"balance\s+date",
    r"account\s+condition",
    r"account\s+designator",
    r"open\s+date",
    r"date\s+updated",
    "contact",
    "phone",
    "address",
    r"date\s+of\s+last\s+activity",
    r"date\s+of\s+last\s+payment",
    r"date\s+of\s+first\s+delinquency",
)
_LABELS = "|".join(_LABEL_NAMES)
_PHRASES = "|".join(name for name in _LABEL_NAMES if r"\s" in name)
_KNOWN_LABEL = re.compile(rf"^\s*(?:{_LABELS})\s*(?:[:#]|$)", re.IGNORECASE)
# A known label with its colon, anywhere a word starts: single-spaced OCR (Tesseract
# joining two columns with one space) runs one labelled value into the next.
_NEXT_LABEL = re.compile(rf"(?<!\S)(?P<name>{_LABELS})\s*[:#]", re.IGNORECASE)
# Later in a value with no colon, a known label can't be told from a word of the value
# when a figure follows it, or when it is two words or more ("Account type").
_BARE_LABEL = re.compile(
    rf"(?<=\s)(?:(?:{_LABELS})(?![a-z])\s*#?\s*\$?\d|(?:{_PHRASES})(?![a-z]))",
    re.IGNORECASE,
)
# One-word labels that are the next field wherever they sit later in a value, with no colon
# and no figure after them. A creditor's name holds no status word either; a status or a
# type may ("Account closed"), so theirs leave those words out. Later in a name, "Creditor"
# or "Lender" is a second account's label that lost its colon; a name may start with either
# word ("Lender Services Inc"), and "company" stays out, since it ends real names.
_FIELD_WORDS = r"remarks|comments|terms|responsibility"
_CREDITOR_STOPS = re.compile(
    rf"(?<=\s)(?:{_FIELD_WORDS}|status|type|opened|closed|reported|creditor|lender)(?![a-z])",
    re.IGNORECASE,
)
_TYPE_STOPS = re.compile(rf"(?<=\s)(?:{_FIELD_WORDS}|status)(?![a-z])", re.IGNORECASE)
_STATUS_STOPS = re.compile(rf"(?<=\s)(?:{_FIELD_WORDS}|type)(?![a-z])", re.IGNORECASE)
# A colon or semicolon left after a word is a label no list knows or a garbled one
# ("Crediter:"); a known label with a period or a semicolon is a colon OCR misread
# ("Status. Open"). Neither is ever part of a value.
_LEFT_LABEL = re.compile(rf"\w\s*[:;]|(?<=\s)(?:{_LABELS})\s*[.;](?=\s*\S)", re.IGNORECASE)
_CREDITOR_LABEL = re.compile(r"creditor|account\s+name|company|lender", re.IGNORECASE)
_STATUS_LABEL = re.compile(r"(?:account\s+)?status", re.IGNORECASE)
_BALANCE_LABEL = re.compile(
    r"current\s+balance|balance\s+owed|account\s+balance|balance", re.IGNORECASE
)
_NUMBER_LABEL = re.compile(
    r"account\s*(?:number|no\.?|#)|acct\.?(?:\s*(?:no\.?|number))?", re.IGNORECASE
)
# A balance label with no colon right after a figure, its own figure beside it: a second
# column's balance whose colon OCR lost ("Balance: $10.00 Balance $20.00"). After a word it
# is another label ("High balance $3,000.00"). Its figure starts as any reading does ("$ 20.00",
# "S20.00", "($20.00)"). No colon between: a label with one is counted as a known label.
_BARE_BALANCE = re.compile(
    rf"\d\)?\s+(?:{_BALANCE.pattern})\s*(?:{VALUE_START.pattern})", re.IGNORECASE
)
# An account number label with no colon or # after it, at the start of a line or right after
# a figure, a number beside it: a second column's account number whose colon OCR lost
# ("Account number: 1111-2222-3333 Acct 4444-5555-6666", "Account no 1111 Account no 4444").
_BARE_NUMBER = re.compile(
    rf"(?:^\s*|\d\)?\s+)(?:{_NUMBER_LABEL.pattern})(?![a-z])\s*[\dXx*]", re.IGNORECASE
)


def _first(block: str, pattern: re.Pattern, stops: re.Pattern) -> str | None:
    """The value beside the first line the label starts, cut at the next known label with
    a colon. None when what is left may still hold another label's value (``stops`` are
    the one-word labels this value never holds): the block is then not read, rather than
    give a creditor an account number or a status a remark."""
    for line in block.splitlines():
        match = pattern.match(line)
        if match is not None:
            value = re.split(r"\s{2,}|\|", match.group(1))[0]
            following = _NEXT_LABEL.search(value)
            if following is not None:
                value = value[: following.start()]
            value = value.strip()
            if (
                account_number_in(value)
                or _BARE_LABEL.search(value)
                or _LEFT_LABEL.search(value)
                or stops.search(value)
            ):
                return None
            return value
    return ""


def _mapped(value: str, table) -> str | None:
    found = [name for name, pattern in table if re.search(pattern, value, re.IGNORECASE)]
    # Open beside any other status contradicts it ("Open Collection agency notified"):
    # the field stays blank rather than take either.
    if "open" in found and len(found) > 1:
        return None
    return found[0] if found else None


# Beside a creditor's name, a figure, a date or a masked group is part of an account
# number or another field's value OCR ran into the name: four digits in a row, a dollar or
# cents figure, a short date, any * (making markdown plain halves "****-****-555" to
# "**-**-555"), or three X with no letter beside them ("XXXXXXXX555", "XXXX-XXXX-555"),
# which leaves a name such as "Exxon" alone.
_NOT_A_NAME = re.compile(
    r"\d{4}|\$\s*\d|\d\.\d{2}\b|\d{1,2}/\d{2,4}|\*|(?<![A-Za-z])[Xx]{3,}(?![A-Za-z])"
)


_ANY_LABEL = re.compile(r"^\s*[A-Za-z0-9#.]+(?:\s+[A-Za-z0-9#.]+)*\s*:\s*\S")


def _merged(block: str) -> bool:
    """A block that is probably two accounts run together: a label no list knows (a
    garbled "Creditor:"), two account numbers or statuses, or a second creditor, account
    number or balance label later on a line (a balance with or without its colon)."""
    lines = block.splitlines()
    if any(_ANY_LABEL.match(line) and not _KNOWN_LABEL.match(line) for line in lines):
        return True
    numbers = sum(1 for line in lines if ACCOUNT_LABEL.search(line))
    labels = [found.group("name") for line in lines for found in _NEXT_LABEL.finditer(line)]
    number_labels = sum(1 for name in labels if _NUMBER_LABEL.fullmatch(name))
    number_labels += sum(len(_BARE_NUMBER.findall(line)) for line in lines)
    creditors = sum(1 for name in labels if _CREDITOR_LABEL.fullmatch(name))
    statuses = sum(1 for name in labels if _STATUS_LABEL.fullmatch(name))
    balances = sum(1 for name in labels if _BALANCE_LABEL.fullmatch(name))
    balances += sum(len(_BARE_BALANCE.findall(line)) for line in lines)
    return numbers > 1 or number_labels > 1 or creditors > 1 or statuses > 1 or balances > 1


def _tradeline(block: str) -> dict | None:
    if _merged(block):
        return None
    name, kind_text, status_text = (
        _first(block, label, stops)
        for label, stops in (
            (_CREDITOR, _CREDITOR_STOPS),
            (_TYPE, _TYPE_STOPS),
            (_STATUS, _STATUS_STOPS),
        )
    )
    if name is None or kind_text is None or status_text is None:
        return None
    if sum(ch.isalpha() for ch in name) < 2 or _NOT_A_NAME.search(name):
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
    kind = _mapped(kind_text, _TYPES)
    if kind:
        line["account_type"] = kind
    status = _mapped(status_text, _STATUSES)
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
