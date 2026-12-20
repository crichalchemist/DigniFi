"""Form 103A's payment schedule, checked against the form's own limits (forms step 4h).

One check, in the form's order, in three places (H2, H3): the Filing fee step runs the browser's copy,
frontend/src/pages/filingFee/installmentGaps.ts, beside each row; the filing-fee PUT runs this one
as its backstop; Form 103A's `requires` runs it again at every prepare. It reads no session or
row: the rows, the fill date and the fee come in, and the gaps go out. One case file,
installmentGapCases.json, holds both copies to the same filled sentences.

Values are checked as sent, never trimmed (R1-7): the page trims before it sends, and an API
client may not. On payment 1, an "on" left out means neither choice was made, and "" means "On or
before this date" was chosen with no date typed (R-11).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from apps.districts.fee_schedule import NO_FILING_FEE
from apps.forms.services.answer_records import is_mm_dd_yyyy, is_plain_amount

from .business_days import why_not_business_day
from .claims import format_figure

# The schedule's sentences, the step's own words (copy.ts holds the same, pinned equal to these).
# DRAFT: counsel C-38
FEE_ROW_AMOUNT_MISSING = "Type an amount for payment {n}."
# DRAFT: counsel C-38
FEE_ROW_AMOUNT_SHAPE = (
    "Check the amount for payment {n}. Use only numbers, with a period before the cents."
)
# DRAFT: counsel C-38
FEE_ROW_AMOUNT_ZERO = "Type an amount above $0 for payment {n}."
# DRAFT: counsel C-38
FEE_ROW_WHEN_MISSING = (
    "For payment 1, choose With the filing of the petition or On or before this date."
)
# DRAFT: counsel C-38
FEE_ROW_DATE_MISSING = "Type the date for payment {n}."
# DRAFT: counsel C-38
FEE_ROW_DATE_SHAPE = "A date is written as MM/DD/YYYY. Check the date for payment {n}."
# DRAFT: counsel C-38
FEE_ROW_DATE_PAST = "The date for payment {n} is before today."
# DRAFT: counsel C-38
FEE_ROW_DATE_LATE = (
    "The date for payment {n} is more than 120 days after today. DigniFi counts from today "
    "because it doesn't know the day you will file."
)
# DRAFT: counsel C-38
FEE_BUSINESS_DAY_WEEKEND = "Form 103A asks for business days. {date} is a {weekday}."
# DRAFT: counsel C-38
FEE_BUSINESS_DAY_HOLIDAY = (
    "Form 103A asks for business days. {date} is a federal holiday. It is {holiday}."
)
# DRAFT: counsel C-38
FEE_BUSINESS_DAY_OBSERVED = (
    "Form 103A asks for business days. {date} is a federal holiday. It is the day off for "
    "{holiday}."
)
# DRAFT: counsel C-38
FEE_TOTAL_NOT_FEE = (
    "Your payments add up to {total}. Form 103A asks for a total equal to the entire fee, {fee}."
)

# Only an API client meets these two (the page stops at four rows and offers the petition choice
# on payment 1 alone), and only Form 103A's card shows the third, so copy.ts holds none of them.
# DRAFT: counsel C-38
FEE_ROW_WITH_PETITION_NOT_FIRST = (
    "Form 103A offers With the filing of the petition for payment 1 only."
)
# DRAFT: counsel C-38
FEE_TOO_MANY = "Form 103A takes up to four payments."
# DRAFT: counsel C-38
FORM_103A_NO_SCHEDULE = "Type the payments you propose for Form 103A."

MAX_PAYMENTS = 4
WITH_PETITION = "with_petition"
# DigniFi counts the form's 120 days from the fill date: it doesn't know the filing date.
LAST_DAY = timedelta(days=120)


@dataclass(frozen=True)
class InstallmentGap:
    """One reason a schedule can't stand: `row` is the payment's place among the rows sent,
    from 0, or None for the whole schedule."""

    row: int | None
    message: str


def money(value: Decimal) -> str:
    """A figure as the filer reads it in a sentence: 1253 is "$1,253.00" (R-13)."""
    return "$" + format_figure(value)


def _business_day_gap(typed: str, day: date) -> str | None:
    problem = why_not_business_day(day)
    if problem is None:
        return None
    kind, name = problem
    if kind == "weekend":
        return FEE_BUSINESS_DAY_WEEKEND.format(date=typed, weekday=name)
    shape = FEE_BUSINESS_DAY_HOLIDAY if kind == "holiday" else FEE_BUSINESS_DAY_OBSERVED
    filled = shape.format(date=typed, holiday=name)
    # A name that ends in a period ("…King, Jr.") takes the sentence's own (Ruling 4h-5).
    return filled[:-1] if filled.endswith("..") else filled


def _first_gap(index: int, row: Mapping, today: date) -> str | None:
    """The row's first gap in the form's order (OC §2.3), or None: the amount, then when it is
    paid, then the date's shape, then the date against today, day 120 and the business days."""
    n = index + 1
    amount = row.get("amount")
    if amount is None or amount == "":
        return FEE_ROW_AMOUNT_MISSING.format(n=n)
    if not is_plain_amount(amount):
        return FEE_ROW_AMOUNT_SHAPE.format(n=n)
    if Decimal(amount) == 0:
        return FEE_ROW_AMOUNT_ZERO.format(n=n)
    on = row.get("on")  # None only when left out: the PUT refuses a null
    if on == WITH_PETITION:
        return None if index == 0 else FEE_ROW_WITH_PETITION_NOT_FIRST
    if on is None and index == 0:
        return FEE_ROW_WHEN_MISSING
    if on is None or on == "":
        return FEE_ROW_DATE_MISSING.format(n=n)
    if not is_mm_dd_yyyy(on):
        return FEE_ROW_DATE_SHAPE.format(n=n)
    day = datetime.strptime(on, "%m/%d/%Y").date()
    if day < today:
        return FEE_ROW_DATE_PAST.format(n=n)
    if day > today + LAST_DAY:
        return FEE_ROW_DATE_LATE.format(n=n)
    return _business_day_gap(on, day)


def row_gaps(rows: list[Mapping], today: date) -> list[InstallmentGap]:
    """Each row's first gap, in row order; more than four rows are one gap alone."""
    if len(rows) > MAX_PAYMENTS:
        return [InstallmentGap(None, FEE_TOO_MANY)]
    gaps = []
    for index, row in enumerate(rows):
        message = _first_gap(index, row, today)
        if message is not None:
            gaps.append(InstallmentGap(index, message))
    return gaps


def total_gap(rows: list[Mapping], fee: Decimal) -> InstallmentGap | None:
    """The total against the entire fee, both named, or None when they are equal. Read only once
    no row gap stands, so every amount is plain."""
    total = sum((Decimal(row["amount"]) for row in rows), Decimal(0))
    if total == fee:
        return None
    return InstallmentGap(None, FEE_TOTAL_NOT_FEE.format(total=money(total), fee=money(fee)))


def schedule_gaps(rows: list[Mapping], today: date, fee: Decimal | None) -> list[InstallmentGap]:
    """The whole check: the rows' gaps, else no fee in force, else the total. An empty schedule
    is no gap: it saves, and Form 103A refuses it on its own (H3, PF-21)."""
    if not rows:
        return []
    gaps = row_gaps(rows, today)
    if gaps:
        return gaps
    if fee is None:
        return [InstallmentGap(None, NO_FILING_FEE)]
    gap = total_gap(rows, fee)
    return [] if gap is None else [gap]
