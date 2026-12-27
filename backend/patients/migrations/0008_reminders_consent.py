from django.db import migrations, models


def switch_off(apps, schema_editor):
    """Reminders used to be on by default, without a question: nobody can prove a consent."""
    Patient = apps.get_model("patients", "Patient")
    Patient.objects.filter(reminders_enabled=True, reminders_consent_at__isnull=True).update(reminders_enabled=False)


class Migration(migrations.Migration):
    dependencies = [("patients", "0007_english_admin_labels")]

    operations = [
        migrations.AddField(
            model_name="patient",
            name="reminders_consent_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Consent to reminders given on"),
        ),
        migrations.AlterField(
            model_name="patient",
            name="reminders_enabled",
            field=models.BooleanField(
                default=False,
                help_text="Only tick this if the patient has expressly agreed. The date is saved as proof.",
                verbose_name="Appointment reminders by e-mail",
            ),
        ),
        migrations.RunPython(switch_off, migrations.RunPython.noop),
    ]
