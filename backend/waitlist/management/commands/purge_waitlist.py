from django.core.management.base import BaseCommand

from waitlist.services import purge_ended


class Command(BaseCommand):
    help = "Delete waiting list entries 30 days after the end of their period."

    def handle(self, *args, **options):
        self.stdout.write(f"Gelöschte Wartelisten-Einträge: {purge_ended()}")
