"""Load the amendment fee ($34, then $38 from 2026-12-01) as the court's fee schedule shows it."""

from datetime import date
from decimal import Decimal

from django.db import migrations

# Kept here, not imported, because a migration must keep running the code it shipped with.
# The court's fee schedule page lists "Amendment to Debtor's Schedule of Creditors, List of
# Creditors or Mailing List" in two columns: the schedule edition "Effective 12/01/2023" ($34)
# and "FEES Effective 12/01/26" ($38). The court's required-documents sheet agrees: "Amended
# Schedules $34 $38".
SOURCE = "https://www.ilnb.uscourts.gov/fee-schedule"
ROWS = [
    {
        "effective_date": date(2023, 12, 1),
        "valid_through": date(2026, 11, 30),
        "source_url": SOURCE,
        "amount": Decimal("34.00"),
    },
    {
        "effective_date": date(2026, 12, 1),
        "valid_through": None,
        "source_url": SOURCE,
        "amount": Decimal("38.00"),
    },
]


def load_rows(apps, schema_editor):
    model = apps.get_model("districts", "AmendmentFeeSchedule")
    for row in ROWS:
        model.objects.create(**row)


def unload_rows(apps, schema_editor):
    model = apps.get_model("districts", "AmendmentFeeSchedule")
    for row in ROWS:
        model.objects.filter(effective_date=row["effective_date"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("districts", "0014_amendmentfeeschedule"),
    ]

    operations = [
        migrations.RunPython(load_rows, unload_rows),
    ]
