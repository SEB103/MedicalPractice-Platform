from pathlib import Path

from django.core.management.base import BaseCommand

from cms.sample_forms import anamnesis_form_pdf


class Command(BaseCommand):
    help = "Write a fictional, blank sample Anamnesebogen (PDF) to upload in 'Erstbesuch' for demos."

    def add_arguments(self, parser):
        parser.add_argument("path", help="Target file, e.g. anamnesebogen-muster.pdf")

    def handle(self, *args, path, **options):
        target = Path(path)
        target.write_bytes(anamnesis_form_pdf())
        self.stdout.write(f"Muster-Anamnesebogen geschrieben: {target} ({target.stat().st_size} Bytes)")
