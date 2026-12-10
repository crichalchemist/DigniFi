"""Forms step 4j: count, then drop, the form data column (J1).

One column goes. Nothing reads it: forms `0006` blanked every row before this, and the form's
values live in the encrypted `field_values`. First one `AuditLog` row is written, holding only
the table's row count: no value, no id and no filer. The count row:

- `generated_forms.form_data`

This migration is the point after which the values exist only in backups taken before it.

The reverse brings the column back empty with its default, never a stored value: {} on every
held form.

Undoing it alone is `migrate forms 0013`, run with 4j's code; then deploy or check out the
older code at once. Between the two, 4j's code can't create a row of `generated_forms`: the
column comes back NOT NULL with no database default. On Heroku, run both steps under maintenance
mode. Intake `0056`'s "while the newer release is live" does not hold for these drops.

For an older release, follow intake `0056`'s rollback paragraph: first migrate each app back to
that release's leaf migrations (`showmigrations` on that release's code lists them), with the
newer code still checked out, and only then deploy the older code.

Applying it again after an undo writes one more set of count rows.
"""

from django.db import migrations

APP = "forms"
COLUMNS = (("GeneratedForm", "generated_forms", "form_data"),)


def count(apps, schema_editor):
    AuditLog = apps.get_model("audit", "AuditLog")
    for model, table, column in COLUMNS:
        n = apps.get_model(APP, model).objects.count()
        AuditLog.objects.create(
            user=None,
            action="retired_column_dropped",
            resource_type=f"{table}.{column}",
            details={"count": n},
        )


class Migration(migrations.Migration):
    dependencies = [
        ("forms", "0013_form_103a"),
        ("audit", "0003_fix_user_agent_default"),
    ]

    operations = [
        migrations.RunPython(count, migrations.RunPython.noop),
        migrations.RemoveField(model_name="generatedform", name="form_data"),
    ]
