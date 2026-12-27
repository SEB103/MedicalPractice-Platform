from django.core.management.base import BaseCommand

from waitlist.services import notify_waiting


class Command(BaseCommand):
    help = "Tell patients on the waiting list about free times (run every 15 minutes)."

    def handle(self, *args, **options):
        run = notify_waiting()
        self.stdout.write(f"Warteliste: {run.sent} E-Mails gesendet, fehlgeschlagen: {run.failed}")
