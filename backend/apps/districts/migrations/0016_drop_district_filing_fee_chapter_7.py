"""Forms step 4j: count, then drop, the district's retired Chapter 7 fee column (J1).

`districts_district.filing_fee_chapter_7` goes. Nothing reads it: the fee in force comes from the
dated `FilingFeeSchedule`. First one `AuditLog` row is written, holding only the table's row
count: no value, no id and no district. The count row:

- `districts_district.filing_fee_chapter_7`

This migration is the point after which the values exist only in backups taken before it.

The reverse brings the column back with 338.00 on every held row, never a stored value (B14): an
`AlterField` gives the column that default before `RemoveField` drops it, so the undo can re-add
it NOT NULL over rows that already exist.

Undoing it alone is `migrate districts 0015`, run with 4j's code; then deploy or check out the
older code at once. Between the two, 4j's code can't create a row of `districts_district`: the
column comes back NOT NULL with no database default. On Heroku, run both steps under maintenance
mode. Intake `0056`'s "while the newer release is live" does not hold for these drops.

For an older release, follow intake `0056`'s rollback paragraph: first migrate each app back to
that release's leaf migrations (`showmigrations` on that release's code lists them), with the
newer code still checked out, and only then deploy the older code.

Applying it again after an undo writes one more count row.
"""

from decimal import Decimal

from django.db import migrations, models

APP = "districts"
COLUMNS = (("District", "districts_district", "filing_fee_chapter_7"),)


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
        ("districts", "0015_amendment_fee_schedule_2023_2026"),
        ("audit", "0003_fix_user_agent_default"),
    ]

    operations = [
        migrations.RunPython(count, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="district",
            name="filing_fee_chapter_7",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("338.00"),
                help_text="Chapter 7 filing fee (USD).",
                max_digits=10,
            ),
        ),
        migrations.RemoveField(
            model_name="district",
            name="filing_fee_chapter_7",
        ),
    ]
