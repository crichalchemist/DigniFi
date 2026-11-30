from django.db import migrations


def forward(apps, schema_editor):
    """The last few years, part 2 is step 11, so Review moves from 11 to 12.

    A value outside 1-11, stored before update_step checked its range (DIG-151), is left alone; a 12
    (none should exist) is left as is and reads as Review.
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=11).update(current_step=12)


def reverse(apps, schema_editor):
    """Moves 12 back to 11.

    An 11 (the last few years, part 2) stays 11, the old Review, the step after step 10. Undoing
    this migration and then 0051 lands a Review session on 10 (12 to 11 to 10).
    """
    IntakeSession = apps.get_model("intake", "IntakeSession")
    IntakeSession.objects.filter(current_step=12).update(current_step=11)


class Migration(migrations.Migration):
    dependencies = [
        ("intake", "0052_property_affairs_answers"),
    ]

    operations = [
        migrations.RunPython(forward, reverse),
    ]
