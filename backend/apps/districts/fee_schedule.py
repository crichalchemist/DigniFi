"""The Chapter 7 filing fee in force on the day the forms are filled.

The installment schedule and Form 103A both add up to the court's fee. The fee is looked up
through `in_force` on the fill date, like every dated table, and is refused in its own sentence
when none applies.
"""

from datetime import date

from .dated_tables import NoTableInForce, fill_date, in_force
from .models import FilingFeeSchedule

FILING_FEE_TABLE = "Chapter 7 filing fee"
# The server keeps this name; frontend/src/constants/copy.ts holds the same sentence as
# FEE_NO_FEE, pinned equal to it.
# DRAFT: counsel C-38
NO_FILING_FEE = (
    "DigniFi doesn't have the filing fee for today's date yet, so it can't check your payments "
    "or prepare Form 103A."
)


class NoFilingFee(NoTableInForce):
    """No fee row applies on the fill date; the refusal says so in the fee page's words."""

    def __init__(self, table: str, on: date) -> None:
        self.table = table
        self.on = on
        ValueError.__init__(self, NO_FILING_FEE)


def filing_fee_in_force(on: date | None = None) -> FilingFeeSchedule:
    """The fee row in force on `on`, or on the fill date when no day is given.

    Raises:
        NoFilingFee: no row has started yet, or the newest one has ended. `in_force` logs it
            once, with the table and the date.
    """
    try:
        return in_force(FilingFeeSchedule.objects.all(), on or fill_date(), FILING_FEE_TABLE)
    except NoTableInForce as exc:
        raise NoFilingFee(exc.table, exc.on) from None
