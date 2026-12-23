from django.contrib.auth.management import create_permissions
from django.db import migrations

from accounts.roles import PRAXISLEITUNG


def grant(apps, schema_editor):
    app_config = apps.get_app_config("texts")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    group = Group.objects.filter(name=PRAXISLEITUNG).first()
    if group is not None:
        group.permissions.add(
            *Permission.objects.filter(content_type__app_label="texts", codename__in=("view_text", "change_text"))
        )


class Migration(migrations.Migration):
    dependencies = [("texts", "0001_initial"), ("patients", "0006_export_erase_permissions")]

    operations = [migrations.RunPython(grant, migrations.RunPython.noop)]
