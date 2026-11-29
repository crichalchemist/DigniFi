from django.db import migrations


def forward(apps, schema_editor):
    """The last few years, part 1 is step 10, so Review moves from 10 to 11.

    A value outside 1-10, stored before update_step checked its range (DIG-151), is left alone.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=10).update(current_step=11)


def reverse(apps, schema_editor):
    """Moves 11 back to 10.

    A 10 (the last few years) stays 10, the old Review, the step after Your Plans.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=11).update(current_step=10)


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0050_financial_affairs_answers"),
    ]

    operations = [
        migrations.RunPython(forward, reverse),
    ]
