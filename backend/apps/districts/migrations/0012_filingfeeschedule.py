from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("districts", "0011_section_104_2025"),
    ]

    operations = [
        migrations.CreateModel(
            name="FilingFeeSchedule",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("effective_date", models.DateField(help_text="First day this table applies.")),
                (
                    "valid_through",
                    models.DateField(
                        blank=True,
                        help_text="Last day before the table's next scheduled change. Empty means it stays in force until a newer row replaces it.",
                        null=True,
                    ),
                ),
                (
                    "source_url",
                    models.URLField(
                        blank=True,
                        default="",
                        help_text="Where the table is published.",
                        max_length=300,
                    ),
                ),
                (
                    "amount",
                    models.DecimalField(
                        decimal_places=2,
                        help_text="The Chapter 7 filing fee in dollars.",
                        max_digits=8,
                    ),
                ),
            ],
            options={
                "verbose_name": "Chapter 7 filing fee",
                "ordering": ["-effective_date"],
            },
        ),
        migrations.AddConstraint(
            model_name="filingfeeschedule",
            constraint=models.UniqueConstraint(
                fields=("effective_date",), name="unique_filing_fee_effective_date"
            ),
        ),
    ]
