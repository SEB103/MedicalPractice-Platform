from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone


class Command(BaseCommand):
    help = "Delete expired rows of the database cache (request counters contain IP addresses)."

    def handle(self, *args, **options):
        table = connection.ops.quote_name(settings.CACHES["default"]["LOCATION"])
        with connection.cursor() as cursor:
            cursor.execute(f"DELETE FROM {table} WHERE expires < %s", [timezone.now()])
            self.stdout.write(f"Deleted {cursor.rowcount} expired cache rows.")
