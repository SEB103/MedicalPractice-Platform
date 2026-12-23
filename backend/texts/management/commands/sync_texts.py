from django.core.management.base import BaseCommand

from texts.catalog import sync


class Command(BaseCommand):
    help = "Load i18n/catalog/*.json into the database; texts edited by the practice are kept."

    def handle(self, *args, **options):
        result = sync()
        self.stdout.write(f"Neue Texte: {result['added']}, aktualisiert: {result['updated']}")
        for key in result["obsolete"]:
            self.stdout.write(f"Nicht mehr im Katalog: {key}")
