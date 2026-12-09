"""The court's amendment fee in force on the day the forms are filled.

The signing and filing guide names the fee for amending the list of creditors. It is looked up
through `in_force` on the fill date, like every dated table, and the refusal is left as
`NoTableInForce`: the exception's message is the income-figures default, so no caller shows it
to a filer.
"""

from datetime import date

from .dated_tables import fill_date, in_force
from .models import AmendmentFeeSchedule

AMENDMENT_FEE_TABLE = "Amendment fee"


def amendment_fee_in_force(on: date | None = None) -> AmendmentFeeSchedule:
    """The fee row in force on `on`, or on the fill date when no day is given.

    Raises:
        NoTableInForce: no row has started yet, or the newest one has ended. `in_force` logs it
            once, with the table and the date.
    """
    return in_force(AmendmentFeeSchedule.objects.all(), on or fill_date(), AMENDMENT_FEE_TABLE)
