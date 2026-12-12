"""A pay stub's employer, and nothing else. Gross pay and dates are never read: a
current-versus-year-to-date mix-up would silently inflate the figure DIG-176 may read."""

import re

from .bill import _creditor_name

_EMPLOYER = re.compile(
    r"^\s*(?:employer(?:\s+name)?|company(?:\s+name)?)\s*[:\-]\s*(\S.*)$", re.IGNORECASE
)
_STUB_WORDS = re.compile(
    r"pay\s*stub|earnings\s+statement|pay\s+period|net\s+pay|gross\s+pay", re.IGNORECASE
)


def read_paystub(text: str) -> dict:
    for line in text.splitlines():
        match = _EMPLOYER.match(line)
        if match is not None:
            name = re.split(r"\s{2,}|\|", match.group(1))[0].strip()
            if sum(ch.isalpha() for ch in name) >= 2:
                return {"employer_name": name}
    if _STUB_WORDS.search(text):
        return {"employer_name": _creditor_name(text)}
    return {"employer_name": ""}
