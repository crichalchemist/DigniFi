"""Money, read strictly. A value that doesn't match exactly is not a value."""

import re
from decimal import Decimal

# Optional $, a whole part with no leading zero and comma groups of exactly three, and
# exactly two decimals. "$,034.81" and "034.81" (a dropped leading digit) both fail.
_MONEY = re.compile(r"\$?(0|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)\.(\d{2})")
# What a label's value may look like before it is judged: anything shaped like a number.
VALUE_TOKEN = re.compile(r"\$?[\d,.]*\d[\d,.]*")


def parse_money(text: str) -> Decimal | None:
    match = _MONEY.fullmatch(text.strip())
    if match is None:
        return None
    return Decimal(match.group(1).replace(",", "") + "." + match.group(2))
