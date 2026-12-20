"""One function routes the means test: `MeansTest.calculate` stores what it returns, and the
Means test step's gate reads the same answer without storing anything."""

import json

import pytest
from django.contrib.auth import get_user_model

from apps.eligibility.means_route import means_route
from apps.eligibility.models import MeansTest
from apps.eligibility.tests.means_cases import CASES, build_session

User = get_user_model()
pytestmark = pytest.mark.usefixtures("means_standards_2026", "section_104_2025")


@pytest.fixture
def user(db):
    return User.objects.create_user(username="router", email="r@example.com", password="x")


def _same_but_the_clock(details: dict) -> dict:
    return {key: value for key, value in details.items() if key != "calculated_at"}


# case -> (outcome, open_on, tables_gap is set)
ROUTES = {
    "below_median": ("at_or_below_median", None, False),
    "not_consumer": ("not_consumer", None, False),
    "veteran_exemption": ("veteran_exemption", None, False),
    "military_exclusion": ("military_exclusion", None, False),
    "open_on_debts": ("cannot_work_out", "debts", False),
    "no_122a2_table": ("cannot_work_out", None, True),
    # above the median with 122A-2 unanswered: nothing to work out yet
    "above_median": ("cannot_work_out", None, False),
    "worked_out": (None, None, False),  # answered: presumption or no_presumption
}


@pytest.mark.parametrize("case", CASES)
def test_calculate_and_means_route_agree(user, case):
    session = build_session(user, case)
    route = means_route(session, session.district)

    outcome, open_on, tables_gap = ROUTES[case]
    if outcome is None:
        assert route.outcome in ("presumption", "no_presumption")
        assert route.above_median
    else:
        assert route.outcome == outcome
    assert route.details["open_on"] == open_on
    assert (route.details["tables_gap"] is not None) == tables_gap

    stored = MeansTest(session=session, district=session.district)
    outcome = stored.calculate()

    assert outcome == route.outcome == stored.outcome
    assert stored.calculated_cmi == route.cmi
    assert stored.median_income_threshold == route.median_income_threshold
    assert _same_but_the_clock(stored.get_calculation_details()) == _same_but_the_clock(
        json.loads(json.dumps(route.details))
    )


def test_means_route_writes_nothing_and_caches_nothing(user):
    session = build_session(user, "above_median")
    before = MeansTest.objects.count()

    means_route(session, session.district)

    assert MeansTest.objects.count() == before
    assert getattr(session, "means_test", None) is None
