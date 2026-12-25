from django.core.management import call_command
from django.db import migrations

TABLE = "django_cache"  # settings.CACHES["default"]["LOCATION"]


def create_table(apps, schema_editor):
    call_command("createcachetable", TABLE, database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_english_admin_labels")]

    operations = [
        migrations.RunPython(create_table, migrations.RunPython.noop),
        migrations.RunSQL(migrations.RunSQL.noop, f'DROP TABLE IF EXISTS "{TABLE}"'),
    ]
