"""Reading a labelled value out of text lines, shared by the bill and the report."""

import re
from decimal import Decimal

from .money import VALUE_TOKEN, parse_money

INVALID = object()
_CREDIT_OPEN = re.compile(r"\$?\s*[-(\u2212\u2013]")
_CREDIT_CLOSE = re.compile(r"\s*(?:[-)\u2212\u2013]|cr\b|credit\b)", re.IGNORECASE)
_GAP = re.compile(r"\s{2,}|\|")
# A value OCR damaged but meant as one: "$ 45.00", "S45.00" (the $ read as S), "§45.00".
_ATTEMPT = re.compile(r"[$S\u00a7]?\s*\d")
# Where any reading starts: a credit, a number-shaped token or a damaged figure, the three
# things ``_reading`` takes as a value rather than as nothing.
VALUE_START = re.compile(rf"{_CREDIT_OPEN.pattern}|{VALUE_TOKEN.pattern}|{_ATTEMPT.pattern}")


def segments(line: str) -> list[str]:
    """A line's cells: a table row reads as several, each starting at its own label."""
    return [part.strip() for part in _GAP.split(line) if part.strip()]


def labelled_values(text: str, label: re.Pattern) -> list[Decimal | object]:
    """The value beside each label that starts a cell, in text order.

    A value that isn't strict money is ``INVALID``, never skipped: the caller blanks the
    amount rather than take another label's figure over it. A label with nothing
    number-shaped beside it (a sentence, "by Dec 5") is not a reading and is left out.
    """
    lines = text.splitlines()
    found: list[Decimal | object] = []
    for index, line in enumerate(lines):
        cells = segments(line)
        for position, cell in enumerate(cells):
            match = label.match(cell)
            if match is None:
                continue
            rest = cell[match.end() :].lstrip(" :.")
            if not rest and position + 1 < len(cells):
                rest = cells[position + 1]
            # The next line only answers a label that is alone on its line. Beside other
            # cells it is a column header, and the next line's first cell is another column.
            if not rest and len(cells) == 1 and index + 1 < len(lines):
                following = segments(lines[index + 1])
                rest = following[0] if following else ""
            found.extend(_reading(rest))
    return found


def _reading(rest: str) -> list[Decimal | object]:
    """The value at the start of ``rest``: a figure, ``INVALID``, or nothing at all when
    no number starts there."""
    if _CREDIT_OPEN.match(rest):
        return [INVALID]  # a minus sign or parentheses: a credit, not a debt
    token = VALUE_TOKEN.match(rest)
    if token is None:
        return [INVALID] if _ATTEMPT.match(rest) else []
    value = parse_money(token.group(0))
    if value is None or _CREDIT_CLOSE.match(rest[token.end() :]):
        return [INVALID]
    return [value]


def inline_values(text: str, label: re.Pattern) -> list[Decimal | object]:
    """The value beside each label that sits later in a cell, right after a figure, as
    single-spaced OCR runs a row together ("Amount Due $45.00 Current Balance $1,234.56").
    Only for checking agreement: an amount is never taken from one of these. A label after
    a word ("Minimum amount due") is another label, not this one."""
    found: list[Decimal | object] = []
    for line in text.splitlines():
        for cell in segments(line):
            for match in label.finditer(cell):
                before = cell[: match.start()]
                if not re.search(r"\d\)?\s+$", before):
                    continue
                found.extend(_reading(cell[match.end() :].lstrip(" :.")))
    return found


_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+", re.MULTILINE)
_EMPHASIS = re.compile(r"(\*\*|__)(.+?)\1")
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


def plain_text(text: str) -> str:
    """opendataloader's markdown as plain lines: no heading marks (a large letterhead comes
    out as "# Name"), no bold or underline marks, no table rule rows. Plain text passes
    through unchanged."""
    text = _EMPHASIS.sub(r"\2", _HEADING.sub("", text))
    return "\n".join(line for line in text.splitlines() if not _TABLE_RULE.match(line))
