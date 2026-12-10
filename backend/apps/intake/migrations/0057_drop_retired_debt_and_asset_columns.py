"""Forms step 4j: count, then drop, the retired debt and asset columns (J1).

Four columns go. Nothing reads them: Schedules D and E/F sort a debt by the filer's own answers
and by its links, and Schedule A/B takes no loan figure. First one `AuditLog` row per column is
written, holding only the table's row count: no value, no id and no filer. The count rows:

- `debt_info.consumer_business_classification`
- `debt_info.priority_classification`
- `debt_info.is_priority`
- `asset_info.amount_owed`

This migration is the point after which the values exist only in backups taken before it.

The reverse brings each column back empty with its default, never a stored value: "consumer",
"unsecured" and False on every held debt, and 0 on every held asset.

Undoing it alone is `migrate intake 0056`, run with 4j's code; then deploy or check out the
older code at once. Between the two, 4j's code can't create a row of `debt_info` or
`asset_info`: the column comes back NOT NULL with no database default. On Heroku, run both steps
under maintenance mode. Intake `0056`'s "while the newer release is live" does not hold for these
drops.

For an older release, follow intake `0056`'s rollback paragraph: first migrate each app back to
that release's leaf migrations (`showmigrations` on that release's code lists them), with the
newer code still checked out, and only then deploy the older code.

Applying it again after an undo writes one more set of count rows.
"""

from django.db import migrations

APP = "intake"
COLUMNS = (
    ("DebtInfo", "debt_info", "consumer_business_classification"),
    ("DebtInfo", "debt_info", "priority_classification"),
    ("DebtInfo", "debt_info", "is_priority"),
    ("AssetInfo", "asset_info", "amount_owed"),
)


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
        ("intake", "0056_drop_form_answers_and_sofa_tables"),
        ("audit", "0003_fix_user_agent_default"),
    ]

    operations = [
        migrations.RunPython(count, migrations.RunPython.noop),
        migrations.RemoveField(model_name="debtinfo", name="consumer_business_classification"),
        migrations.RemoveField(model_name="debtinfo", name="priority_classification"),
        migrations.RemoveField(model_name="debtinfo", name="is_priority"),
        migrations.RemoveField(model_name="assetinfo", name="amount_owed"),
    ]
