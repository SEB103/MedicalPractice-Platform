from django.db import migrations, models
from django.db.models import F


def move_reason_to_note(apps, schema_editor):
    """Until now the only note was shown on the website although the form did not say so.

    It becomes the internal note; the practice decides again what visitors may read.
    """
    closures = apps.get_model("practice", "Closure").objects
    closures.exclude(reason="").update(internal_note=F("reason"), reason="")


def move_note_to_reason(apps, schema_editor):
    closures = apps.get_model("practice", "Closure").objects
    closures.filter(reason="").update(reason=F("internal_note"))


class Migration(migrations.Migration):
    dependencies = [("practice", "0007_field_help_texts")]

    operations = [
        migrations.AddField(
            model_name="closure",
            name="internal_note",
            field=models.CharField(
                blank=True, help_text="Only visible to the practice team.", max_length=120, verbose_name="Internal note"
            ),
        ),
        migrations.AlterField(
            model_name="closure",
            name="reason",
            field=models.CharField(
                blank=True,
                help_text="Visible to every visitor, e.g. “Practice holiday”. Leave empty to show only the dates.",
                max_length=120,
                verbose_name="Text for the website",
            ),
        ),
        migrations.RunPython(move_reason_to_note, move_note_to_reason),
    ]
