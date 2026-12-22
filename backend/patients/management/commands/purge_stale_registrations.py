from django.core.management.base import BaseCommand

from patients.retention import UNAPPROVED_DAYS, UNCONFIRMED_DAYS, purge_stale_registrations


class Command(BaseCommand):
    help = (
        f"Delete website registrations with an unconfirmed e-mail after {UNCONFIRMED_DAYS} days and "
        f"unapproved or rejected ones after {UNAPPROVED_DAYS} days (run daily)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count, delete nothing.")

    def handle(self, *args, dry_run=False, **options):
        run = purge_stale_registrations(dry_run=dry_run)
        prefix = "Zu löschen" if dry_run else "Gelöscht"
        self.stdout.write(
            f"{prefix}: {run.unconfirmed} unbestätigte, {run.unapproved} nicht freigegebene Registrierungen"
        )
