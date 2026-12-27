from django.core.management.base import BaseCommand

from notifications.calls import purge


class Command(BaseCommand):
    help = "Delete finished entries of the call list after 30 days."

    def handle(self, *args, **options):
        self.stdout.write(f"Gelöschte Anrufe: {purge()}")
