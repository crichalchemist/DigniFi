from django.db import migrations


def forward(apps, schema_editor):
    """Means test is step 14, so Review moves from 14 to 15."""
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=14).update(current_step=15)


def reverse(apps, schema_editor):
    """Moves 14 and 15 back to 14.

    A 14 (Means test) stays 14, the old Review, the step after Exempt property.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step__in=(14, 15)).update(current_step=14)


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0059_shift_current_step_for_fee_and_exemptions"),
    ]

    operations = [
        migrations.RunPython(forward, reverse),
    ]
