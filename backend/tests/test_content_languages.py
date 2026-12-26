"""Practice texts in German and English (stage E5). All content is fictional."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.roles import PRAXISLEITUNG
from cms.models import FaqItem, FirstVisit, LegalPage, PracticeContact, SiteContent
from practice.models import Service

pytestmark = pytest.mark.django_db


def content(lang=None, header=None):
    client = APIClient()
    query = f"?lang={lang}" if lang else ""
    extra = {"HTTP_X_LANGUAGE": header} if header else {}
    return client.get(reverse("api-content") + query, **extra).json()


def test_content_api_returns_english_when_filled():
    site = SiteContent.load()
    site.headline, site.headline_en = "Medizin mit Zeit.", "Medicine that takes time."
    site.values = [("value", {"icon": "eco", "title": "Ganzheitlich", "text": "Alles gehört zusammen."})]
    site.values_en = [("value", {"icon": "eco", "title": "Seen as a whole", "text": "It all belongs together."})]
    site.save()
    contact = PracticeContact.load()
    contact.telephone_hours, contact.telephone_hours_en = "Mo–Fr 8–12 Uhr", "Mon–Fri 8 am–12 pm"
    contact.save()
    first_visit = FirstVisit.load()
    first_visit.hint_en = "Please arrive 15 minutes early."
    first_visit.save()
    FaqItem.objects.create(question="Frage?", answer="Antwort.", question_en="Question?", answer_en="Answer.")

    for body in (content("en"), content(header="en")):
        assert body["language"] == "en"
        assert body["site"]["headline"] == "Medicine that takes time."
        assert body["site"]["values"][0]["title"] == "Seen as a whole"
        assert body["contact"]["telephone_hours"] == "Mon–Fri 8 am–12 pm"
        assert body["first_visit"]["hint"] == "Please arrive 15 minutes early."
        assert body["faq"] == [{"q": "Question?", "a": "Answer."}]

    german = content()
    assert german["language"] == "de"
    assert german["site"]["headline"] == "Medizin mit Zeit."
    assert german["faq"] == [{"q": "Frage?", "a": "Antwort."}]


def test_content_api_falls_back_to_german():
    site = SiteContent.load()
    site.headline, site.intro_en = "Medizin mit Zeit.", "Only the English intro."
    site.save()
    # A half-translated FAQ entry is shown in German as a whole, never mixed.
    FaqItem.objects.create(question="Frage?", answer="Antwort.", question_en="Question?")

    english = content("en")
    assert english["site"]["headline"] == "Medizin mit Zeit."
    assert english["site"]["intro"] == "Only the English intro."
    assert english["faq"] == [{"q": "Frage?", "a": "Antwort."}]
    # German visitors get English where only English is filled.
    assert content("de")["site"]["intro"] == "Only the English intro."
    # Unknown languages fall back to German.
    assert content("fr")["language"] == "de"


def test_legal_page_english_has_binding_note():
    page = LegalPage.objects.get(slug=LegalPage.Slug.IMPRESSUM)
    assert content("en")["legal"]["impressum"]["language"] == "de"  # no translation yet

    page.title_en = "Legal notice"
    page.save()
    assert content("en")["legal"]["impressum"]["language"] == "de"  # title alone is not enough

    page.sections_en = [("section", {"heading": "Provider", "text": "Praxis Linden (fictional)."})]
    page.save()
    legal = content("en")["legal"]["impressum"]
    assert legal["language"] == "en" and legal["title"] == "Legal notice"
    assert legal["sections"] == [{"heading": "Provider", "text": "Praxis Linden (fictional)."}]
    assert content("de")["legal"]["impressum"]["language"] == "de"


def test_service_names_localized_in_availability():
    service = Service.objects.create(
        title="Beratung",
        title_en="Consultation",
        description="Gespräch",
        introduction="Einführung",
        introduction_en="Introduction",
        preparation="Fragen notieren",
        preparation_en="Write down questions",
    )
    client = APIClient()
    english = client.get(reverse("api-services"), HTTP_X_LANGUAGE="en").json()
    item = next(s for s in english if s["id"] == service.pk)
    assert item["title"] == "Consultation" and item["description"] == "Gespräch"
    german = client.get(reverse("api-services")).json()
    assert next(s for s in german if s["id"] == service.pk)["title"] == "Beratung"

    detail = next(s for s in content("en")["services"] if s["id"] == str(service.pk))
    assert detail["introduction"] == "Introduction" and detail["preparation"] == ["Write down questions"]


def test_admin_edit_pages_show_language_tabs(client):
    doctor = get_user_model().objects.create_user("dr.linden@example.invalid", "Demo-Passwort-2026!")
    doctor.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    client.force_login(doctor)
    service = Service.objects.create(title="Beratung")
    for url in (
        reverse("wagtailsettings:edit", args=["cms", "sitecontent"]),
        reverse("wagtailsettings:edit", args=["cms", "firstvisit"]),
        reverse("service:edit", args=[service.pk]),
        reverse("wagtailsnippets_cms_legalpage:edit", args=[LegalPage.objects.first().pk]),
    ):
        page = client.get(url, follow=True)
        assert page.status_code == 200, url
        html = page.content.decode()
        assert "Englisch" in html and "Deutsch" in html, url
