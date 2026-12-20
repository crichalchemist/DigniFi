from django.db import migrations


def forward(apps, schema_editor):
    """Filing fee and Exempt property are steps 12 and 13, so Review moves from 12 to 14.

    A value outside 1-12, stored before update_step checked its range (DIG-151), is left alone.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=12).update(current_step=14)


def reverse(apps, schema_editor):
    """Moves 13 and 14 back to 12.

    A 12 (Filing fee) stays 12, the old Review, the step after step 11.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step__in=(13, 14)).update(current_step=12)


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0058_exemptionclaim_had_property"),
    ]

    operations = [
        migrations.RunPython(forward, reverse),
    ]
