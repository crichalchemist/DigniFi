"""Load the Chapter 7 filing fee ($338) as the court's fee schedule page shows it."""

from datetime import date
from decimal import Decimal

from django.db import migrations

# Kept here, not imported, because a migration must keep running the code it shipped with.
# The $338 total has applied since 2020-12-01, and 2023-12-01 is the schedule edition the
# court's page shows; the page also shows a column "FEES Effective 12/01/26" at $338.
# $338 is $245 (28 U.S.C. § 1930(a)(1)(A)) plus $78 (Item 8) plus $15 (Item 9).
ROW_2023 = {
    "effective_date": date(2023, 12, 1),
    "valid_through": None,
    "source_url": "https://www.ilnb.uscourts.gov/fee-schedule",
    "amount": Decimal("338.00"),
}


def load_2023(apps, schema_editor):
    apps.get_model("districts", "FilingFeeSchedule").objects.create(**ROW_2023)


def unload_2023(apps, schema_editor):
    apps.get_model("districts", "FilingFeeSchedule").objects.filter(
        effective_date=ROW_2023["effective_date"]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("districts", "0012_filingfeeschedule"),
    ]

    operations = [
        migrations.RunPython(load_2023, unload_2023),
    ]
