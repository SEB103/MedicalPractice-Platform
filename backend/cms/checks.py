"""``manage.py check --deploy`` refuses a production start with unreviewed legal texts."""

from django.core.checks import Error, Tags, register
from django.db import DatabaseError


@register(Tags.compatibility, deploy=True)
def legal_pages_reviewed(app_configs=None, **kwargs):
    from .models import LegalPage

    try:
        pages = {page.slug: page for page in LegalPage.objects.all()}
    except DatabaseError:  # Tables not migrated yet: migrate reports that itself.
        return []
    errors = []
    for slug, label in LegalPage.Slug.choices:
        page = pages.get(slug)
        if page is None or page.reviewed_at is None:
            errors.append(
                Error(
                    f"Rechtliche Seite „{label}“ ist nicht von der Praxis geprüft.",
                    hint="Text vervollständigen, prüfen lassen und „Von der Praxis geprüft am“ setzen.",
                    id="cms.E001",
                )
            )
        elif page.placeholders_left:
            errors.append(
                Error(
                    f"Rechtliche Seite „{label}“ enthält noch Platzhalter „[… ergänzen]“.",
                    id="cms.E002",
                )
            )
    return errors
