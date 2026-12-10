"""Forms step 4j, Task 4: the form data column, blank since forms step 1, is counted, then dropped.

Business intent: `GeneratedForm.form_data` once held Form 121's full SSN in plain JSON. Forms
`0006` blanked every row and nothing has read or written it since; the form's values live in the
encrypted `field_values`. Dropping the column writes one `AuditLog` row with the table's row
count and no value. Undoing the drop brings the column back as `{}` on every held row.
"""

import json

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import FieldDoesNotExist
from django.db import connection

from apps.districts.models import District
from apps.forms.models import GeneratedForm

User = get_user_model()

BEFORE = [
    ("forms", "0013_form_103a"),
    ("audit", "0003_fix_user_agent_default"),
]
AFTER = [
    ("forms", "0014_drop_generatedform_form_data"),
    ("audit", "0003_fix_user_agent_default"),
]
ACTION = "retired_column_dropped"
FORM_DATA_COLUMN = "generated_forms.form_data"

ON_POSTGRES = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="needs Postgres: real column types; CI runs it with config.settings.test_postgres",
)


@pytest.fixture
def migrate(transactional_db):
    """Migrate to a migration and return the models as they were there.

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


def _district():
    return District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
    )


def _row(apps, district, n, form_data):
    """A row on its own session: GeneratedForm is unique on (session, form_type)."""
    user = User.objects.create_user(username=f"filer{n}", password="pw")
    IntakeSession = apps.get_model("intake", "IntakeSession")
    GeneratedForm = apps.get_model("forms", "GeneratedForm")
    session = IntakeSession.objects.create(user_id=user.pk, district_id=district.pk)
    return GeneratedForm.objects.create(
        session_id=session.pk,
        form_type="form_121",
        status="generated",
        field_values="",
        form_data=form_data,
    )


def _counts(apps):
    AuditLog = apps.get_model("audit", "AuditLog")
    return [
        (r.resource_type, r.details, r.user_id)
        for r in AuditLog.objects.filter(action=ACTION, resource_type=FORM_DATA_COLUMN).order_by(
            "pk"
        )
    ]


def _columns(table):
    with connection.cursor() as cursor:
        return [c.name for c in connection.introspection.get_table_description(cursor, table)]


def _drop_and_undo(migrate):
    apps = migrate(BEFORE)
    apps.get_model("audit", "AuditLog").objects.filter(action=ACTION).delete()
    district = _district()
    _row(apps, district, 1, {"Debtor1a.SSNum": "Demo"})
    _row(apps, district, 2, {})

    after = migrate(AFTER)
    AuditLog = after.get_model("audit", "AuditLog")
    assert _counts(after) == [(FORM_DATA_COLUMN, {"count": 2}, None)]
    rows = AuditLog.objects.filter(action=ACTION, resource_type=FORM_DATA_COLUMN)
    assert not any("Demo" in json.dumps(r.details) for r in rows)
    assert "form_data" not in _columns("generated_forms")

    back = migrate(BEFORE)
    forms = back.get_model("forms", "GeneratedForm").objects.order_by("pk")
    assert [f.form_data for f in forms] == [{}, {}]


@pytest.mark.slow
def test_dropping_form_data_counts_the_forms_and_undoing_brings_back_empty_json(migrate):
    _drop_and_undo(migrate)


@pytest.mark.postgres
@ON_POSTGRES
def test_dropping_form_data_counts_the_forms_and_undoing_brings_back_empty_json_on_postgres(
    migrate,
):
    _drop_and_undo(migrate)


def test_a_generated_form_has_no_form_data():
    with pytest.raises(FieldDoesNotExist):
        GeneratedForm._meta.get_field("form_data")
