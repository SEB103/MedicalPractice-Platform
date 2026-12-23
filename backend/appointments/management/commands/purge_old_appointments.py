from django.core.management.base import BaseCommand

from appointments.retention import purge_old_appointments


class Command(BaseCommand):
    help = "Delete appointments older than the retention period set in Terminregeln (if any)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count, delete nothing.")

    def handle(self, *args, dry_run=False, **options):
        count = purge_old_appointments(dry_run=dry_run)
        if count is None:
            self.stdout.write("Keine Aufbewahrungsfrist festgelegt: nichts gelöscht.")
        elif dry_run:
            self.stdout.write(f"Zu löschende Termine: {count} (nichts gelöscht)")
        else:
            self.stdout.write(f"Gelöschte Termine: {count}")
