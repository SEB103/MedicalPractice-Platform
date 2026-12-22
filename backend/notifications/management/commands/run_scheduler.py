from django.core.management.base import BaseCommand

from notifications import scheduler


class Command(BaseCommand):
    help = "Run periodic jobs (reminders every 15 minutes, nightly clean-ups) until stopped."

    def handle(self, *args, **options):
        scheduler.run_forever()
