"""Forms step 4j: count, then drop, the retired means test columns (J1).

Six columns go. Nothing reads them: 3h1 moved the means test to Form 122A-2's own arithmetic and
to `outcome`, and no screen, form or reply uses the old figures or the pass flag. First one
`AuditLog` row per column is written, holding only the table's row count: no value, no id and no
filer. The count rows:

- `means_tests.total_allowable_expenses`
- `means_tests.disposable_income`
- `means_tests.priority_debts_monthly`
- `means_tests.passes_above_median`
- `means_tests.above_median_calculated`
- `means_tests.passes_means_test`

This migration is the point after which the values exist only in backups taken before it.

The reverse brings each column back empty with its default, never a stored value: 0 on every
held row for the three amounts, False for the two flags and no value (null) for
`passes_means_test`.

Undoing it brings `passes_means_test` back empty on every row, so undoing eligibility `0005`
afterwards refuses each one (`_no_result`). Below `0007`, restore the backup, or delete the
`means_tests` rows first; the means test works them out again.

Undoing it alone is `migrate eligibility 0007`, run with 4j's code; then deploy or check out the
older code at once. Between the two, 4j's code can't create a row of `means_tests`: the column
comes back NOT NULL with no database default. On Heroku, run both steps under maintenance mode.
Intake `0056`'s "while the newer release is live" does not hold for these drops. That second
sentence holds for the five NOT NULL columns; it does not apply to `passes_means_test`, which is
nullable.

For an older release, follow intake `0056`'s rollback paragraph: first migrate each app back to
that release's leaf migrations (`showmigrations` on that release's code lists them), with the
newer code still checked out, and only then deploy the older code.

Applying it again after an undo writes one more set of count rows.
"""

from django.db import migrations

APP = "eligibility"
COLUMNS = (
    ("MeansTest", "means_tests", "total_allowable_expenses"),
    ("MeansTest", "means_tests", "disposable_income"),
    ("MeansTest", "means_tests", "priority_debts_monthly"),
    ("MeansTest", "means_tests", "passes_above_median"),
    ("MeansTest", "means_tests", "above_median_calculated"),
    ("MeansTest", "means_tests", "passes_means_test"),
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
        ("eligibility", "0007_meanstest_outcome_help_text"),
        ("audit", "0003_fix_user_agent_default"),
    ]

    operations = [
        migrations.RunPython(count, migrations.RunPython.noop),
        migrations.RemoveField(model_name="meanstest", name="total_allowable_expenses"),
        migrations.RemoveField(model_name="meanstest", name="disposable_income"),
        migrations.RemoveField(model_name="meanstest", name="priority_debts_monthly"),
        migrations.RemoveField(model_name="meanstest", name="passes_above_median"),
        migrations.RemoveField(model_name="meanstest", name="above_median_calculated"),
        migrations.RemoveField(model_name="meanstest", name="passes_means_test"),
    ]
