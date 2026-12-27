from django.contrib.auth.management import create_permissions
from django.db import migrations

ROLES = {
    "Empfang": ["handle_calltask"],
    "Praxisleitung": ["handle_calltask", "change_messagesettings"],
}


def grant(apps, schema_editor):
    app_config = apps.get_app_config("notifications")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for name, codenames in ROLES.items():
        group = Group.objects.filter(name=name).first()
        if group is not None:
            permissions = Permission.objects.filter(content_type__app_label="notifications", codename__in=codenames)
            group.permissions.add(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0002_message_settings_and_calls"),
        ("appointments", "0002_practice_roles"),
        ("cms", "0002_practice_roles"),
    ]

    operations = [migrations.RunPython(grant, migrations.RunPython.noop)]
