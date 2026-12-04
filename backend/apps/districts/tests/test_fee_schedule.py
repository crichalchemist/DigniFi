"""The Chapter 7 filing fee in force on the day the forms are filled (forms step 4h, T1).

Business intent: the installment schedule DigniFi checks and Form 103A prints must add up to
the court's fee, so the fee is the court's own figure for the fill date, never a constant in
code and never an older row standing in for a missing one. The $338 row is loaded by a data
migration, so every database has it without a loaddata step. Lookup tests set their own date;
the rest run on the root conftest's 2026-10-16.
"""

import logging
from datetime import date
from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.districts.dated_tables import NoTableInForce
from apps.districts.fee_schedule import (
    FILING_FEE_TABLE,
    NO_FILING_FEE,
    NoFilingFee,
    filing_fee_in_force,
)
from apps.districts.models import FilingFeeSchedule

SOURCE_2023 = "https://www.ilnb.uscourts.gov/fee-schedule"
BEFORE_2023 = [("districts", "0012_filingfeeschedule")]
WITH_2023 = [("districts", "0013_filing_fee_schedule_2023")]

ON_POSTGRES = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: real column types; CI runs it with config.settings.test_postgres",
)


def test_the_chapter_7_fee_in_force_on_the_fill_date_is_338(db):
    row = filing_fee_in_force()

    assert row.amount == Decimal("338.00")
    assert row.effective_date == date(2023, 12, 1)
    assert row.valid_through is None
    assert row.source_url == SOURCE_2023


def test_no_fee_before_the_first_row_refuses_in_its_own_words(db, caplog):
    with caplog.at_level(logging.ERROR, logger="apps.districts.dated_tables"):
        with pytest.raises(NoFilingFee) as raised:
            filing_fee_in_force(date(2023, 11, 30))

    assert isinstance(raised.value, NoTableInForce)
    assert str(raised.value) == NO_FILING_FEE
    assert str(raised.value) == (
        "DigniFi doesn't have the filing fee for today's date yet, so it can't check your "
        "payments or prepare Form 103A."
    )
    lines = [r.getMessage() for r in caplog.records if r.name == "apps.districts.dated_tables"]
    assert len(lines) == 1
    assert FILING_FEE_TABLE == "Chapter 7 filing fee"
    assert FILING_FEE_TABLE in lines[0]
    assert "2023-11-30" in lines[0]


def test_a_later_row_takes_over_on_its_own_date(db):
    FilingFeeSchedule.objects.create(effective_date=date(2027, 12, 1), amount=Decimal("350.00"))

    assert filing_fee_in_force(date(2027, 12, 1)).amount == Decimal("350.00")
    assert filing_fee_in_force(date(2027, 11, 30)).amount == Decimal("338.00")


@pytest.mark.django_db(transaction=True)
def test_the_restore_fixture_puts_the_migrated_row_back(request):
    FilingFeeSchedule.objects.all().delete()

    request.getfixturevalue("filing_fee_2023")

    assert filing_fee_in_force().amount == Decimal("338.00")


def test_the_restore_fixture_leaves_a_migrated_row_alone(filing_fee_2023):
    assert FilingFeeSchedule.objects.count() == 1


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
    before = migrate(BEFORE_2023).get_model("districts", "FilingFeeSchedule")
    assert before.objects.count() == 0

    after = migrate(WITH_2023).get_model("districts", "FilingFeeSchedule")
    assert list(
        after.objects.values_list("amount", "effective_date", "valid_through", "source_url")
    ) == [(Decimal("338.00"), date(2023, 12, 1), None, SOURCE_2023)]


@pytest.mark.slow
def test_undoing_the_2023_fee_removes_its_row_and_redoing_it_loads_it_once(migrate):
    _round_trip(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_undoing_the_2023_fee_removes_its_row_and_redoing_it_loads_it_once_on_postgres(migrate):
    _round_trip(migrate)
