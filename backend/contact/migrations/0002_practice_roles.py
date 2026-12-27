from django.contrib.auth.management import create_permissions
from django.db import migrations

ROLES = {
    "Empfang": ["view_contactmessage", "handle_contactmessage"],
    "Praxisleitung": [
        "view_contactmessage",
        "handle_contactmessage",
        "delete_contactmessage",
        "change_contactsettings",
    ],
}


def grant(apps, schema_editor):
    app_config = apps.get_app_config("contact")
    app_config.models_module = True
    create_permissions(app_config, apps=apps, verbosity=0)
    app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for name, codenames in ROLES.items():
        group = Group.objects.filter(name=name).first()
        if group is not None:
            permissions = Permission.objects.filter(content_type__app_label="contact", codename__in=codenames)
            group.permissions.add(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("contact", "0001_initial"),
        ("appointments", "0002_practice_roles"),
        ("cms", "0002_practice_roles"),
    ]

    operations = [migrations.RunPython(grant, migrations.RunPython.noop)]
