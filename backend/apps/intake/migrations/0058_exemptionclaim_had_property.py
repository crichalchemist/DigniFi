"""Every row stored before this migration had a property chosen."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0057_drop_retired_debt_and_asset_columns"),
    ]

    operations = [
        migrations.AddField(
            model_name="exemptionclaim",
            name="had_property",
            field=models.BooleanField(db_default=True, default=True),
        ),
    ]
