from django.contrib.auth.management import create_permissions
from django.db import migrations

from accounts.roles import PRAXISLEITUNG

CODENAMES = ("export_patient", "erase_patient")


def grant(apps, schema_editor):
    app_config = apps.get_app_config("patients")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    group = Group.objects.filter(name=PRAXISLEITUNG).first()
    if group is not None:
        group.permissions.add(
            *Permission.objects.filter(content_type__app_label="patients", codename__in=CODENAMES)
        )


class Migration(migrations.Migration):
    dependencies = [("patients", "0005_privacy_notice")]

    operations = [
        migrations.AlterModelOptions(
            name="patient",
            options={
                "permissions": [
                    ("approve_patient", "Kann Patienten freigeben, ablehnen und verbinden"),
                    ("block_patient", "Kann Patienten sperren"),
                    ("export_patient", "Kann die Datenauskunft eines Patienten erstellen"),
                    ("erase_patient", "Kann einen Patienten mit allen Daten löschen"),
                ],
                "verbose_name": "Patient",
                "verbose_name_plural": "Patienten",
            },
        ),
        migrations.RunPython(grant, migrations.RunPython.noop),
    ]
