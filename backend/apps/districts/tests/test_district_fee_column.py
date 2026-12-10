"""Forms step 4j, Task 1: the district's retired Chapter 7 fee column is counted, then dropped.

Business intent: the Chapter 7 fee is read from the dated `FilingFeeSchedule`, never from
`District`, so the column holds nothing anyone reads. Dropping it writes one `AuditLog` row with
the table's row count. Undoing the drop brings the column back with 338.00 on every held row,
never a stored value, so no district is left without a fee column value.
"""

from decimal import Decimal

import pytest
from django.core.exceptions import FieldDoesNotExist
from django.db import connection

from apps.districts.models import District

BEFORE = [
    ("districts", "0015_amendment_fee_schedule_2023_2026"),
    ("audit", "0003_fix_user_agent_default"),
]
AFTER = [
    ("districts", "0016_drop_district_filing_fee_chapter_7"),
    ("audit", "0003_fix_user_agent_default"),
]
ACTION = "retired_column_dropped"
FEE_COLUMN = "districts_district.filing_fee_chapter_7"

ON_POSTGRES = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: real column types; CI runs it with config.settings.test_postgres",
)


@pytest.fixture
def migrate(transactional_db):
    """Migrate to the given nodes and return the models as they were there.

    SQLite can't change a schema inside the test's transaction, hence transactional_db.
    Afterwards the database returns to the latest migrations for the tests that follow.
    """
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connection)

    def to(targets):
        executor.loader.build_graph()
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    yield to
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def _clear(apps):
    apps.get_model("audit", "AuditLog").objects.filter(action=ACTION).delete()


def _counts(apps):
    AuditLog = apps.get_model("audit", "AuditLog")
    return [
        (r.resource_type, r.details, r.user_id)
        for r in AuditLog.objects.filter(action=ACTION, resource_type=FEE_COLUMN).order_by("pk")
    ]


def _columns(table):
    with connection.cursor() as cursor:
        return [c.name for c in connection.introspection.get_table_description(cursor, table)]


def _drop_and_undo(migrate):
    apps = migrate(BEFORE)
    _clear(apps)
    District = apps.get_model("districts", "District")
    District.objects.create(
        code="ilnd",
        name="Demo Northern",
        state="IL",
        court_name="Demo Court",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    District.objects.create(
        code="ilcd",
        name="Demo Central",
        state="IL",
        court_name="Demo Court",
        filing_fee_chapter_7=Decimal("0.00"),
    )

    after = migrate(AFTER)
    assert _counts(after) == [(FEE_COLUMN, {"count": 2}, None)]
    assert "filing_fee_chapter_7" not in _columns("districts_district")

    back = migrate(BEFORE)
    assert list(
        back.get_model("districts", "District")
        .objects.order_by("code")
        .values_list("code", "filing_fee_chapter_7")
    ) == [("ilcd", Decimal("338.00")), ("ilnd", Decimal("338.00"))]


@pytest.mark.slow
def test_dropping_the_district_fee_counts_the_rows_and_undoing_refills_each_with_338(migrate):
    _drop_and_undo(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_dropping_the_district_fee_counts_the_rows_and_undoing_refills_each_with_338_on_postgres(
    migrate,
):
    _drop_and_undo(migrate)


def test_a_district_has_no_filing_fee_column():
    with pytest.raises(FieldDoesNotExist):
        District._meta.get_field("filing_fee_chapter_7")
