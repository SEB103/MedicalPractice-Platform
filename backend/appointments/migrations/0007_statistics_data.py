"""Fill the statistics fields of existing appointments and give Praxisleitung the report."""

from django.contrib.auth.management import create_permissions
from django.db import migrations
from django.db.models import F


def forwards(apps, schema_editor):
    Appointment = apps.get_model("appointments", "Appointment")
    Appointment.objects.filter(patient__user__isnull=False, created_by=F("patient__user")).update(booked_online=True)
    replaced = Appointment.objects.filter(
        replaces__isnull=False, status__in=("requested", "confirmed", "no_show")
    ).values("replaces")
    Appointment.objects.filter(status="cancelled", pk__in=replaced).update(moved=True)

    app_config = apps.get_app_config("appointments")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    group = apps.get_model("auth", "Group").objects.filter(name="Praxisleitung").first()
    if group is not None:
        Permission = apps.get_model("auth", "Permission")
        group.permissions.add(
            *Permission.objects.filter(content_type__app_label="appointments", codename="view_statistics")
        )


class Migration(migrations.Migration):
    dependencies = [("appointments", "0006_statistics")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
