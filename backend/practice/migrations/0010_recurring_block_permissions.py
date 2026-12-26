from django.contrib.auth.management import create_permissions
from django.db import migrations


def grant(apps, schema_editor):
    app_config = apps.get_app_config("practice")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    group = Group.objects.filter(name="Praxisleitung").first()
    if group is not None:
        group.permissions.add(
            *Permission.objects.filter(content_type__app_label="practice", content_type__model="recurringblock")
        )


class Migration(migrations.Migration):
    dependencies = [
        ("practice", "0009_federal_state_and_recurring_blocks"),
        ("appointments", "0002_practice_roles"),
    ]

    operations = [migrations.RunPython(grant, migrations.RunPython.noop)]
