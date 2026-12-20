"""The Means test step's gaps: the page's own questions, listed for Complete, only where the
page asks them, and never by writing a row."""

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.districts.dated_tables import fill_date
from apps.districts.means_standards import MeansStandards
from apps.eligibility.means_inputs import page_answers, read_inputs, read_tables
from apps.eligibility.means_lines import MeansTableKeyMissing
from apps.eligibility.models import MeansTest
from apps.eligibility.tests.means_cases import CASES, build_session
from apps.intake.means_gaps import means_test_step_gaps
from apps.intake.means_page import means_page
from apps.intake.means_test import means_test_gaps

User = get_user_model()
pytestmark = pytest.mark.usefixtures("means_standards_2026", "section_104_2025")


@pytest.fixture
def user(db):
    return User.objects.create_user(username="gater", email="g@example.com", password="x")


def _writes(queries):
    return [q["sql"] for q in queries if q["sql"].split()[0] in ("INSERT", "UPDATE", "DELETE")]


def test_gaps_list_every_open_question_of_a_filer_above_the_median(user):
    session = build_session(user, "above_median")
    tables, _ = read_tables(fill_date())

    gaps = means_test_step_gaps(session)

    expected = means_test_gaps(read_inputs(session), tables, page_answers(session))
    assert expected
    assert [str(g) for g in gaps] == expected
    assert {(g.step, g.kind) for g in gaps} == {("means_test", "gate")}


@pytest.mark.parametrize(
    "case", ["below_median", "not_consumer", "veteran_exemption", "military_exclusion"]
)
def test_no_gap_below_the_median_or_under_a_supp_outcome(user, case):
    assert means_test_step_gaps(build_session(user, case)) == []


def test_no_gap_open_on_debts(user):
    assert means_test_step_gaps(build_session(user, "open_on_debts")) == []


def test_no_gap_while_the_income_step_has_one(user):
    session = build_session(user, "above_median")
    income = session.income_info
    income.marital_status = None
    income.save()

    assert means_test_step_gaps(session) == []


def test_no_gap_for_a_missing_median_table(user):
    session = build_session(user, "above_median")
    session.district.median_incomes.all().delete()

    assert means_test_step_gaps(session) == []


def test_no_gap_for_a_missing_122a2_table(user):
    assert means_test_step_gaps(build_session(user, "no_122a2_table")) == []

    session = build_session(user, "above_median")
    MeansStandards.objects.all().delete()
    assert means_test_step_gaps(session) == []


def test_no_gap_for_a_missing_table_key(user, monkeypatch):
    session = build_session(user, "above_median")

    def missing(*args, **kwargs):
        raise MeansTableKeyMissing("a part")

    monkeypatch.setattr("apps.intake.means_gaps.read_tables", missing)
    assert means_test_step_gaps(session) == []

    # and from the route itself
    monkeypatch.setattr("apps.intake.means_gaps.means_route", missing)
    assert means_test_step_gaps(session) == []


def test_form_122a2_line_missing_is_never_a_gate(user):
    from apps.forms.registry import FORM_122A2_LINE_MISSING

    session = build_session(user, "above_median")

    assert FORM_122A2_LINE_MISSING not in {str(g) for g in means_test_step_gaps(session)}


@pytest.mark.parametrize("case", CASES)
def test_the_gate_agrees_with_the_page(user, case):
    session = build_session(user, case)

    gaps = means_test_step_gaps(session)
    page = means_page(session)

    page_asks = page["applies"] is True and page["open_on"] is None and page["gap"] is not None
    assert bool(gaps) == page_asks
    if gaps:
        assert str(gaps[0]) == page["gap"]


def test_the_gates_write_nothing(user):
    session = build_session(user, "above_median")
    before = MeansTest.objects.count()

    with CaptureQueriesContext(connection) as queries:
        means_test_step_gaps(session)

    assert not _writes(queries)
    assert MeansTest.objects.count() == before
    assert getattr(session, "means_test", None) is None
