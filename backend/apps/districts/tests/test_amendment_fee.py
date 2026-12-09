"""The amendment fee in force on the day the forms are filled (forms step 4i-iii, T2).

Business intent: the signing and filing guide tells a filer what the court charges to amend
the list of creditors, and the court's fee moves from $34 to $38 on December 1, 2026. The fee
is the court's own figure for the fill date, never a constant in code and never an older row
standing in for a missing one. Both rows are loaded by a data migration. Lookup tests set
their own date; the rest run on the root conftest's 2026-10-16.
"""

import logging
from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.districts.amendment_fee import AMENDMENT_FEE_TABLE, amendment_fee_in_force
from apps.districts.dated_tables import NoTableInForce
from apps.districts.models import AmendmentFeeSchedule

SOURCE = "https://www.ilnb.uscourts.gov/fee-schedule"
BEFORE_FEES = [("districts", "0013_filing_fee_schedule_2023")]
WITH_TABLE = [("districts", "0014_amendmentfeeschedule")]
WITH_FEES = [("districts", "0015_amendment_fee_schedule_2023_2026")]

ON_POSTGRES = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: real column types; CI runs it with config.settings.test_postgres",
)


def _fields(row):
    return (row.amount, row.effective_date, row.valid_through, row.source_url)


def test_the_amendment_fee_in_force_on_the_fill_date_is_34(db):
    assert _fields(amendment_fee_in_force()) == (
        Decimal("34.00"),
        date(2023, 12, 1),
        date(2026, 11, 30),
        SOURCE,
    )


def test_the_amendment_fee_is_34_on_november_30_2026(db):
    assert amendment_fee_in_force(date(2026, 11, 30)).amount == Decimal("34.00")


def test_the_amendment_fee_is_38_from_december_1_2026(db):
    assert _fields(amendment_fee_in_force(date(2026, 12, 1))) == (
        Decimal("38.00"),
        date(2026, 12, 1),
        None,
        SOURCE,
    )


def test_the_amendment_fee_is_38_in_2030(db):
    assert amendment_fee_in_force(date(2030, 6, 1)).amount == Decimal("38.00")


def test_no_amendment_fee_before_december_2023_refuses_with_one_log_line(db, caplog):
    with caplog.at_level(logging.ERROR, logger="apps.districts.dated_tables"):
        with pytest.raises(NoTableInForce):
            amendment_fee_in_force(date(2023, 11, 30))

    lines = [r.getMessage() for r in caplog.records if r.name == "apps.districts.dated_tables"]
    assert len(lines) == 1
    assert AMENDMENT_FEE_TABLE == "Amendment fee"
    assert AMENDMENT_FEE_TABLE in lines[0]
    assert "2023-11-30" in lines[0]


@pytest.mark.django_db(transaction=True)
def test_the_restore_fixture_puts_both_migrated_rows_back(request):
    AmendmentFeeSchedule.objects.all().delete()

    request.getfixturevalue("amendment_fees")

    assert AmendmentFeeSchedule.objects.count() == 2


def test_the_restore_fixture_leaves_the_migrated_rows_alone(amendment_fees):
    assert AmendmentFeeSchedule.objects.count() == 2


# ── The data migration (a migration, not a fixture) ──


@pytest.fixture
def migrate(transactional_db):
    """Migrate the districts app to a migration and return the models as they were there.

    SQLite can't change a schema inside the test's transaction, hence transactional_db.
    Afterwards the database returns to the latest migrations for the tests that follow.
    """
    executor = MigrationExecutor(connection)

    def to(targets):
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    yield to
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def _round_trip(migrate):
    empty = migrate(WITH_TABLE).get_model("districts", "AmendmentFeeSchedule")
    assert empty.objects.count() == 0

    loaded = migrate(WITH_FEES).get_model("districts", "AmendmentFeeSchedule")
    assert [_fields(r) for r in loaded.objects.order_by("-effective_date")] == [
        (Decimal("38.00"), date(2026, 12, 1), None, SOURCE),
        (Decimal("34.00"), date(2023, 12, 1), date(2026, 11, 30), SOURCE),
    ]


@pytest.mark.slow
def test_undoing_the_amendment_fees_removes_both_rows_and_redoing_loads_them_once(migrate):
    _round_trip(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_undoing_the_amendment_fees_removes_both_rows_and_redoing_loads_them_once_on_postgres(
    migrate,
):
    _round_trip(migrate)
