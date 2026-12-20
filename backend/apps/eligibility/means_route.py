"""Which way the means test routes a session: the one body `MeansTest.calculate` stores and the
Means test step's gate reads. It builds no `MeansTest`, so it writes nothing and caches nothing
on the session (Django caches an unsaved reverse one-to-one row)."""

from dataclasses import dataclass
from decimal import Decimal

from django.utils import timezone

from apps.districts.dated_tables import fill_date, in_force
from apps.districts.means_standards import NoMeansTestTable
from apps.intake.household import count_family_size
from apps.intake.income import floored_net

from .cmi import (
    counted_spouse_income,
    household_cmi,
    household_members,
    income_step_gaps,
    is_above_median,
    spouse_monthly_income,
)
from .means_inputs import read_inputs, read_tables
from .means_lines import CANNOT_WORK_OUT, route_outcome, work_out

# The means test's dated table, by the name its refusals log and calculation_details records.
MEDIAN_TABLE = "Census median income"


@dataclass(frozen=True)
class MeansRoute:
    cmi: Decimal
    spouse_cmi: Decimal | None
    family_size: int
    median_income_threshold: Decimal
    above_median: bool
    outcome: str
    details: dict


def means_route(session, district) -> MeansRoute:
    """Work the means test out for `session` in `district`, without saving.

    Raises:
        IncomeStepGap: The first gap the Income step leaves (3e1 spec §9.1), before any count
            is read, so no household is sized until the filer has answered it
        NoTableInForce: If no median income table is in force on the fill date
        MeansTableKeyMissing: If a means-test table lacks a key the form's lines need
    """
    gaps = income_step_gaps(session)
    if gaps:
        raise gaps[0]
    income_info = session.income_info

    # Current Monthly Income (CMI), without Social Security: the filer's, plus the spouse's
    # (122A-1 column B) for a filer living with them (3e1 spec §5.3)
    cmi = household_cmi(session)
    spouse_cmi = spouse_monthly_income(session)

    # 122A-1 line 13, which sizes the median: the filer and everyone living with them
    family_size = count_family_size(household_members(session))

    # The district's median income table in force on the day the forms are filled.
    # None in force raises NoTableInForce; no older table stands in.
    median_table = in_force(
        district.median_incomes.all(),
        fill_date(),
        MEDIAN_TABLE,
        district.code,
    )

    median_income_threshold = median_table.get_median_income(family_size)

    # CMI is monthly; the Census median is annual, so annualize per 11 U.S.C. § 707(b)(7).
    annualized_cmi = cmi * Decimal("12")

    # The median is looked up first; Form 122A-1Supp's route then decides, in the form's order,
    # before the median comparison (4d-R2). Only a filer the route leaves above the median has
    # the 122A-2 tables read, so a filer at or below it is never refused for a lapsed 122A-2
    # table. Every caller has raised the Income step's gaps above, before read_inputs counts the
    # household (C-ORDER). The record is read here, not through forms.registry's reader:
    # eligibility importing forms would be a cycle.
    record = getattr(session, "petition_answers", None)
    answers = record.get_answers() if record is not None else {}
    above_median = is_above_median(cmi, median_income_threshold)
    routed = route_outcome(answers, above_median)
    details: dict = {}
    if routed == CANNOT_WORK_OUT:
        # Line 16 or a military question is still open on Amounts Owed (4d-R27)
        details["open_on"] = "debts"
    if routed is not None:
        outcome = routed
    else:
        try:
            tables, used = read_tables()
        except NoMeansTestTable as exc:
            outcome = CANNOT_WORK_OUT
            details["tables_gap"] = exc.table
        else:
            outcome = work_out(read_inputs(session), tables).outcome
            details["tables"] = used
    details.setdefault("tables", [])
    details.setdefault("tables_gap", None)
    details.setdefault("open_on", None)

    # JSON has no Decimal, and an empty box stays empty.
    income_by_source = {}
    for field in income_info.SOURCE_FIELDS:
        amount = getattr(income_info, field)
        income_by_source[field] = None if amount is None else float(amount)
    spouse_row = counted_spouse_income(session)
    spouse_entries = None if spouse_row is None else spouse_row.get_entries()
    entries = income_info.get_entries()
    details.update(
        {
            "business_net": f"{floored_net(entries, 'business'):.2f}",
            "rental_net": f"{floored_net(entries, 'rental'):.2f}",
            "spouse_business_net": (
                None if spouse_row is None else f"{floored_net(spouse_entries, 'business'):.2f}"
            ),
            "spouse_rental_net": (
                None if spouse_row is None else f"{floored_net(spouse_entries, 'rental'):.2f}"
            ),
            "cmi": float(cmi),
            "annualized_cmi": float(annualized_cmi),
            "median_income_threshold": float(median_income_threshold),
            "median_table": {
                "name": MEDIAN_TABLE,
                "effective_date": median_table.effective_date.isoformat(),
                "valid_through": (
                    median_table.valid_through.isoformat() if median_table.valid_through else None
                ),
                "source_url": median_table.source_url,
            },
            "family_size": family_size,
            "income_by_source": income_by_source,
            "marital_status": income_info.marital_status,
            "spouse_cmi": None if spouse_cmi is None else float(spouse_cmi),
            "calculated_at": timezone.now().isoformat(),
            "statute_citation": "11 U.S.C. § 707(b)",
        }
    )
    return MeansRoute(
        cmi=cmi,
        spouse_cmi=spouse_cmi,
        family_size=family_size,
        median_income_threshold=median_income_threshold,
        above_median=above_median,
        outcome=outcome,
        details=details,
    )
