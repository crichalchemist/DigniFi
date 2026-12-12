"""Reading a labelled value out of text lines, shared by the bill and the report."""

import re
from decimal import Decimal

from .money import VALUE_TOKEN, parse_money

INVALID = object()
_GAP = re.compile(r"\s{2,}|\|")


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
            rest = cell[match.end() :].lstrip(" :.-")
            if not rest and position + 1 < len(cells):
                rest = cells[position + 1]
            if not rest and position + 1 == len(cells) and index + 1 < len(lines):
                following = segments(lines[index + 1])
                rest = following[0] if following else ""
            token = VALUE_TOKEN.match(rest)
            if token is None:
                continue
            value = parse_money(token.group(0))
            found.append(INVALID if value is None else value)
    return found
