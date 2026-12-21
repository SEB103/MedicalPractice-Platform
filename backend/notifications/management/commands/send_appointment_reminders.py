from django.core.management.base import BaseCommand

from notifications.reminders import send_due_reminders


class Command(BaseCommand):
    help = "Send due reminder e-mails for confirmed appointments (run every 15–60 minutes)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count, send nothing.")

    def handle(self, *args, dry_run=False, **options):
        run = send_due_reminders(dry_run=dry_run)
        if dry_run:
            self.stdout.write(f"Fällige Erinnerungen: {run.due} (nichts gesendet)")
            return
        self.stdout.write(f"Erinnerungen gesendet: {run.sent}, fehlgeschlagen: {run.failed}")
