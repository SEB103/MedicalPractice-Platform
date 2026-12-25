"""Go-live checks (``manage.py check --deploy``, run by ``deployment/go-live.sh``).

They never stop a running site; the dashboard warns the Praxisleitung when a public site fails them.
"""

from django.conf import settings
from django.core.checks import Error, Tags, register
from django.db import DatabaseError
from django.utils.translation import gettext_lazy as _


# Default of settings.py and value of .env.prod.example.
PLACEHOLDER_NAMES = {"", "Praxis Linden", "Praxis Beispiel"}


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


@register(Tags.compatibility, deploy=True)
def practice_names_entered(app_configs=None, **kwargs):
    from practice.admin_setup import names_entered

    errors = []
    if settings.PRACTICE_NAME.strip() in PLACEHOLDER_NAMES:
        errors.append(
            Error(
                _("PRACTICE_NAME in the server settings is still a placeholder."),
                hint=_("It is shown in the administration and in authenticator apps."),
                id="cms.E003",
            )
        )
    try:
        entered = names_entered()
    except DatabaseError:
        return errors
    if not entered:
        errors.append(Error(_("The names of the practice and the doctor have not been entered."), id="cms.E004"))
    return errors


def go_live_problems() -> list[str]:
    """What must be finished before the website may be public (for the dashboard)."""
    return [str(error.msg) for error in (*legal_pages_reviewed(), *practice_names_entered())]
