"""``manage.py check --deploy`` refuses a production start with unreviewed legal texts."""

from django.core.checks import Error, Tags, register
from django.db import DatabaseError
from django.utils.translation import gettext_lazy as _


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
                    _("Legal page “%(page)s” has not been reviewed by the practice.") % {"page": label},
                    hint=_("Complete the text, have it reviewed and fill in “Reviewed by the practice on”."),
                    id="cms.E001",
                )
            )
        elif page.placeholders_left:
            errors.append(
                Error(
                    _("Legal page “%(page)s” still contains placeholders “[… ergänzen]”.") % {"page": label},
                    id="cms.E002",
                )
            )
    return errors
