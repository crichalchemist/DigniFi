"""Forms step 4i-ii: count, then drop, the four tables nothing reads any more (I13).

`form_answers`, `sofa_reports`, `sofa_prior_income` and `sofa_creditor_payments` go. First one
`AuditLog` row each is written, holding only the table's row count: no value, no id and no
session. The reverse recreates the four tables empty and keeps the audit rows.

This migration is the point after which the rows exist only in backups taken before it.

Undoing this drop alone is `migrate intake 0055`, run with 4i-ii's code. Rolling the code back to
an older release goes further: first migrate each app back to that release's leaf migrations
(`showmigrations` on that release's code lists them), with the newer code still checked out, and
only then deploy the older code. The older code's graph has none of the newer migrations, so its
own `migrate` leaves them applied, 0056 among them: the tables stay dropped, and that code reads
`form_answers` on every form resolve. The target is intake 0055 alone only when the older release
is 4i-i's. Reversing earlier migrations carries its own losses, outside this one: undoing intake
0030, for example, loses the typed fee-waiver answers.

On Heroku the first step is `heroku run python manage.py migrate <app> <migration>`, once for each
app with that release's leaf, while the newer release is live. `heroku releases:rollback` alone is
the older deploy: its release phase runs the older code's `migrate`, which skips the applied
migrations it doesn't know, so 0056 stays applied and the tables stay dropped.

Applying it again after an undo writes four more rows, each counting the recreated table, so a
database that was rolled back and redeployed holds more than one set.
"""

from django.db import migrations

TABLES = (  # (model, table), children before their parent, as the drop runs
    ("FormAnswer", "form_answers"),
    ("SOFACreditorPayment", "sofa_creditor_payments"),
    ("SOFAPriorIncome", "sofa_prior_income"),
    ("SOFAReport", "sofa_reports"),
)


def count(apps, schema_editor):
    AuditLog = apps.get_model("audit", "AuditLog")
    for model, table in TABLES:
        n = apps.get_model("intake", model).objects.count()
        AuditLog.objects.create(
            user=None, action="retired_table_dropped", resource_type=table, details={"count": n}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0055_exemptionanswers_funds_available"),
        ("audit", "0003_fix_user_agent_default"),
    ]

    operations = [
        migrations.RunPython(count, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="sofacreditorpayment",
            name="report",
        ),
        migrations.RemoveField(
            model_name="sofapriorincome",
            name="report",
        ),
        migrations.RemoveField(
            model_name="sofareport",
            name="session",
        ),
        migrations.DeleteModel(
            name="FormAnswer",
        ),
        migrations.DeleteModel(
            name="SOFACreditorPayment",
        ),
        migrations.DeleteModel(
            name="SOFAPriorIncome",
        ),
        migrations.DeleteModel(
            name="SOFAReport",
        ),
    ]
