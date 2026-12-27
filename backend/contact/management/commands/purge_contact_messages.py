from django.core.management.base import BaseCommand

from contact.services import purge


class Command(BaseCommand):
    help = "Delete messages of the contact form some days after they were marked as done (setting “Contact form”)."

    def handle(self, *args, **options):
        self.stdout.write(f"Gelöschte Nachrichten: {purge()}")
