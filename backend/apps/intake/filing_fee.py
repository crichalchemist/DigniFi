"""What the filing-fee page shows beside Form 101 line 8, as information only (3f spec §6.2),
and the Chapter 7 fee its payment schedule adds up to (4h). Never a verdict: the court decides."""

from apps.districts.dated_tables import NoTableInForce
from apps.districts.fee_schedule import NoFilingFee, filing_fee_in_force
from apps.districts.poverty import poverty_guideline_in_force, poverty_limit_monthly
from apps.eligibility.cmi import IncomeStepGap
from apps.forms.services.fee_waiver import fee_waiver_family, fee_waiver_income


def filing_fee_information(session) -> tuple[dict | None, str | None]:
    """The court's limit for the filer's family and the filer's own 103B line 2 figure, or
    None and why: "income" while the Income step has a gap, "no_table" while no HHS poverty
    guideline is in force on the fill date (in_force logs which). It never blocks a save."""
    try:
        family = fee_waiver_family(session)
        income = fee_waiver_income(session)
    except IncomeStepGap:
        return None, "income"
    try:
        guideline = poverty_guideline_in_force()
    except NoTableInForce:
        return None, "no_table"
    return {
        "family_size": family.total,
        "limit_monthly": f"{poverty_limit_monthly(guideline, family.total):.2f}",
        "guideline": {
            "year": guideline.effective_date.year,
            "effective_date": guideline.effective_date.isoformat(),
            "source_url": guideline.source_url,
        },
        "family_income_monthly": f"{income.total:.2f}",
    }, None


def form_103a_filed(session) -> bool:
    """Whether this session's Form 103A is marked filed. A filed form prints what was filed, so
    nothing reads the stored schedule again and the page stops holding the filer on it (FR-1)."""
    from apps.forms.models import GeneratedForm  # apps.forms imports apps.intake

    return GeneratedForm.objects.filter(
        session=session, form_type="form_103a", status="filed"
    ).exists()


def fee_reply() -> dict | None:
    """The Chapter 7 fee in force on the fill date, with where it comes from, or None while no
    fee row is in force (in_force logs which). It never raises, so the page still loads and
    saves after a teardown has emptied the table (R-3)."""
    try:
        row = filing_fee_in_force()
    except NoFilingFee:
        return None
    return {
        "amount": f"{row.amount:.2f}",
        "source_url": row.source_url,
        "effective_date": row.effective_date.isoformat(),
    }
