"""The Means test step's gaps for Complete (DIG-623): every open question Form 122A-2 asks a
filer it applies to, as gates of step `means_test`. Reads only; builds no `MeansTest`."""

from apps.districts.dated_tables import NoTableInForce
from apps.districts.means_standards import NoMeansTestTable
from apps.eligibility.cmi import income_step_gaps
from apps.eligibility.means_inputs import page_answers, read_inputs, read_tables
from apps.eligibility.means_lines import SUPP_OUTCOMES, MeansTableKeyMissing
from apps.eligibility.means_route import means_route
from apps.intake.means_test import means_test_gaps


def means_test_step_gaps(session) -> list:
    """The page's own gaps, but only where the page asks questions: above the median, under no
    Form 122A-1Supp outcome, and not waiting on Amounts Owed. Anything the page can't read (an
    Income step gap, no income or district, a missing table or table key) is never a gate,
    and neither is `FORM_122A2_LINE_MISSING` (P6)."""
    from apps.intake.completion import Gap

    if income_step_gaps(session):
        return []
    district = getattr(session, "district", None)
    if getattr(session, "income_info", None) is None or district is None:
        return []
    try:
        route = means_route(session, district)
    except (NoTableInForce, MeansTableKeyMissing):
        return []
    if (
        not route.above_median
        or route.outcome in SUPP_OUTCOMES
        or route.details["open_on"] == "debts"
        or route.details["tables_gap"] is not None
    ):
        return []
    try:
        tables, _ = read_tables()
    except (NoMeansTestTable, MeansTableKeyMissing):
        return []
    inputs = read_inputs(session)
    return [
        Gap(message, "means_test", Gap.GATE)
        for message in means_test_gaps(inputs, tables, page_answers(session))
    ]
