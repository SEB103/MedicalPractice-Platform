from django.core.management.base import BaseCommand

from accounts import login_guard


class Command(BaseCommand):
    help = "Delete login attempts older than LOGIN_ATTEMPT_RETENTION_DAYS (default 90)."

    def handle(self, *args, **options):
        deleted = login_guard.purge_old_attempts()
        self.stdout.write(f"Deleted {deleted} login attempts.")
