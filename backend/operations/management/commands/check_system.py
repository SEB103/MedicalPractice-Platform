from django.core.management.base import BaseCommand

from operations.status import check_and_alert


class Command(BaseCommand):
    help = "Check backup, periodic jobs and outgoing e-mail; tell ALERT_EMAIL about new and resolved problems."

    def handle(self, *args, **options):
        found = check_and_alert()
        for problem in found:
            self.stdout.write(problem.text)
        if not found:
            self.stdout.write("OK")
