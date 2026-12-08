"""The facts the signing and filing guide reads off the server: the fill date's two fees and the
filer's division. Read-only information, never a verdict."""

from apps.districts.amendment_fee import amendment_fee_in_force
from apps.districts.counties import ILND_COUNTIES
from apps.districts.dated_tables import NoTableInForce
from apps.intake.filing_fee import fee_reply


def amendment_fee_reply() -> dict | None:
    """The amendment fee in force on the fill date, with where it comes from, or None while no
    row is in force (in_force logs which). It never raises (R-3)."""
    try:
        row = amendment_fee_in_force()
    except NoTableInForce:
        return None
    return {
        "amount": f"{row.amount:.2f}",
        "source_url": row.source_url,
        "effective_date": row.effective_date.isoformat(),
    }


def guide_facts(session) -> dict:
    """The guide's fee, amendment fee and division. It never builds the packet (I9) and never
    raises: a fee with no row in force reads None, and so does a division with no county."""
    household = getattr(session, "household", None)
    county = getattr(household, "county", None)
    return {
        "fee": fee_reply(),
        "amendment_fee": amendment_fee_reply(),
        "division": ILND_COUNTIES.get(county),
    }
