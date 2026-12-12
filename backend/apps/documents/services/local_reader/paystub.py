"""A pay stub's employer, from a labelled line only (a header line may be the filer's own
name: a blank beats a guess), and nothing else. Gross pay and dates are never read: a
current-versus-year-to-date mix-up would silently inflate the figure DIG-176 may read."""

import re

_EMPLOYER = re.compile(
    r"^\s*(?:employer(?:\s+name)?|company(?:\s+name)?)\s*[:\-]\s*(\S.*)$", re.IGNORECASE
)


def read_paystub(text: str) -> dict:
    for line in text.splitlines():
        match = _EMPLOYER.match(line)
        if match is not None:
            name = re.split(r"\s{2,}|\|", match.group(1))[0].strip()
            if sum(ch.isalpha() for ch in name) >= 2:
                return {"employer_name": name}
    return {"employer_name": ""}
