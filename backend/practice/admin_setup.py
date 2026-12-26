"""Setup checklist for a new practice ("Einrichtung"), shown to the Praxisleitung on the admin home page.

Each item checks the database, so it is done as soon as the practice has done the step; the panel
disappears when every item is done.
"""

from dataclasses import dataclass

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django_otp.plugins.otp_totp.models import TOTPDevice
from wagtail.admin.ui.components import Component

from accounts.roles import EMPFANG, PRAXISLEITUNG
from cms.models import LegalPage, PracticeContact, SiteContent
from texts.models import Text

from .models import Service, WeeklyWindow

LABELS = {
    "name": _("Enter the names of the practice and the doctor"),
    "practice": _("Enter address, phone and e-mail of the practice"),
    "website": _("Write the home page and the page about the doctor"),
    "hours": _("Enter consultation times"),
    "service": _("Make at least one appointment type bookable"),
    "legal": _("Complete and review the legal pages"),
    "reception": _("Create an account for the reception (Empfang)"),
    "two_factor": _("Every staff member has set up two-factor login"),
}


@dataclass(frozen=True)
class SetupItem:
    key: str
    done: bool
    url: str

    @property
    def label(self) -> str:
        return str(LABELS[self.key])


def names_entered() -> bool:
    keys = ("brand.name", "brand.doctor_name")
    edited = Text.objects.filter(key__in=keys, language=settings.DEFAULT_SITE_LANGUAGE, edited_by_practice=True)
    return edited.count() == len(keys)


def _website_done() -> bool:
    site = SiteContent.load()
    return bool(site.hero_lead and site.intro and site.about)


def _practice_data_done() -> bool:
    contact = PracticeContact.load()
    return bool(contact.address and contact.phone and contact.email)


def _legal_done() -> bool:
    pages = {page.slug: page for page in LegalPage.objects.all()}
    return all(
        slug in pages and pages[slug].reviewed_at is not None and not pages[slug].placeholders_left
        for slug in LegalPage.Slug.values
    )


def _staff():
    return (
        get_user_model()
        .objects.filter(is_active=True)
        .filter(Q(groups__name__in=[PRAXISLEITUNG, EMPFANG]) | Q(is_superuser=True))
        .distinct()
    )


def _two_factor_done() -> bool:
    with_device = TOTPDevice.objects.filter(confirmed=True).values("user_id")
    return not _staff().exclude(pk__in=with_device).exists()


def setup_checklist() -> list[SetupItem]:
    users = reverse("wagtailusers_users:index")
    names = f"{reverse('texts:index')}?section=brand&language={settings.DEFAULT_SITE_LANGUAGE}"
    return [
        SetupItem("name", names_entered(), names),
        SetupItem("practice", _practice_data_done(), reverse("wagtailsettings:edit", args=["cms", "practicecontact"])),
        SetupItem("website", _website_done(), reverse("wagtailsettings:edit", args=["cms", "sitecontent"])),
        SetupItem("hours", WeeklyWindow.objects.exists(), reverse("weeklywindow:index")),
        SetupItem("service", Service.objects.filter(is_active=True).exists(), reverse("service:index")),
        SetupItem("legal", _legal_done(), reverse("wagtailsnippets_cms_legalpage:list")),
        SetupItem("reception", _staff().filter(groups__name=EMPFANG).exists(), users),
        SetupItem("two_factor", _two_factor_done(), users),
    ]


def is_practice_lead(user) -> bool:
    return user.is_active and user.groups.filter(name=PRAXISLEITUNG).exists()


class SetupPanel(Component):
    """Home page panel with the open setup steps (Praxisleitung only)."""

    name = "practice_setup"
    order = 5
    template_name = "practice/admin/setup_panel.html"

    def __init__(self, items: list[SetupItem]):
        self.items = items

    def get_context_data(self, parent_context):
        return {"items": self.items, "open_count": sum(not item.done for item in self.items)}


class GoLiveWarning(Component):
    """Red home page notice: the website is public although a go-live check fails."""

    name = "go_live_warning"
    order = 1
    template_name = "practice/admin/go_live_warning.html"

    def __init__(self, problems: list[str]):
        self.problems = problems

    def get_context_data(self, parent_context):
        return {"problems": self.problems}
