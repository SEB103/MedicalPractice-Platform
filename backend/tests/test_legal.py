"""Legal pages, privacy-notice proof and retention of stale registrations. All data is fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from cms.checks import legal_pages_reviewed, practice_names_entered
from cms.legal_templates import TEMPLATES
from cms.models import LegalPage
from patients import invitations, retention
from patients import services as patients
from patients.models import Patient
from practice.models import Service, WeeklyWindow
from texts.models import Text

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


def register(email, **extra):
    return patients.register_from_website(
        email=email, password=PASSWORD, first_name="Tom", last_name="Testmann", birth_date=date(1980, 5, 6), **extra
    )


def age(patient, days, confirmed=False):
    then = timezone.now() - timedelta(days=days)
    Patient.objects.filter(pk=patient.pk).update(created_at=then)
    get_user_model().objects.filter(pk=patient.user_id).update(
        date_joined=then, email_verified_at=then if confirmed else None
    )


def test_templates_are_seeded_and_published_as_draft(client):
    assert set(LegalPage.objects.values_list("slug", flat=True)) == set(TEMPLATES) == set(LegalPage.Slug.values)
    legal = client.get(reverse("api-content")).json()["legal"]
    assert legal["impressum"]["reviewed_at"] is None
    impressum = " ".join(s["text"] for s in legal["impressum"]["sections"])
    assert "ec.europa.eu/consumers/odr" not in impressum  # ODR platform closed 20.07.2025
    datenschutz = " ".join(s["text"] for s in legal["datenschutz"]["sections"])
    assert f"{retention.UNCONFIRMED_DAYS} Tagen" in datenschutz and "§ 25 Abs. 2 Nr. 2 TDDDG" in datenschutz


def test_deploy_check_blocks_unreviewed_or_incomplete_texts():
    assert {e.id for e in legal_pages_reviewed()} == {"cms.E001"}
    LegalPage.objects.update(reviewed_at=date(2026, 12, 22))
    assert {e.id for e in legal_pages_reviewed()} == {"cms.E002"}  # placeholders still there
    for page in LegalPage.objects.all():
        page.sections = [("section", {"heading": "Anbieter", "text": "Praxis Linden, Beispielweg 1"})]
        page.save()
    assert legal_pages_reviewed() == []
    LegalPage.objects.filter(slug="impressum").delete()
    assert [e.id for e in legal_pages_reviewed()] == ["cms.E001"]


def test_registration_and_invitation_store_privacy_notice():
    patient = register("tom@example.invalid")
    page = LegalPage.objects.get(slug="datenschutz")
    assert patient.privacy_noticed_at is not None
    assert patient.privacy_notice_version == f"datenschutz@{timezone.localtime(page.updated_at):%Y-%m-%dT%H:%M}"

    reception = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    reception.groups.add(Group.objects.get(name=EMPFANG))
    erika = patients.create_by_staff(
        by=reception,
        first_name="Erika",
        last_name="Musterfrau",
        birth_date=date(1975, 1, 2),
        email="erika@example.invalid",
    )
    assert erika.privacy_noticed_at is None
    invitations.send_invitation(erika, by=reception)
    erika.refresh_from_db()
    invitations.accept_invitation(invitations.invitation_token(erika), PASSWORD)
    erika.refresh_from_db()
    assert erika.privacy_noticed_at is not None and erika.privacy_notice_version.startswith("datenschutz@")


@pytest.mark.parametrize(("days", "moves"), [(None, True), (-30, True), (30, False)])
def test_linking_a_registration_keeps_the_latest_privacy_notice(days, moves):
    """The registration is deleted: without its proof the practice could not show the information was given."""
    target = patients.create_by_staff(
        by=None, first_name="Tom", last_name="Beispiel", birth_date=date(1975, 1, 2), email="tom.alt@example.invalid"
    )
    registration = register("tom@example.invalid")
    if days is not None:
        target.privacy_noticed_at = registration.privacy_noticed_at + timedelta(days=days)
        target.privacy_notice_version = "datenschutz@2026-01-01T08:00"
        target.save()
    source = registration if moves else target
    expected = (source.privacy_noticed_at, source.privacy_notice_version)

    linked = patients.link_registration(registration, target, by=None)

    linked.refresh_from_db()
    assert (linked.privacy_noticed_at, linked.privacy_notice_version) == expected


def test_purge_deletes_only_stale_unapproved_website_registrations(django_capture_on_commit_callbacks):
    User = get_user_model()
    unconfirmed_old = register("alt@example.invalid")
    age(unconfirmed_old, retention.UNCONFIRMED_DAYS + 1)
    unconfirmed_new = register("neu@example.invalid")
    age(unconfirmed_new, retention.UNCONFIRMED_DAYS - 1)
    confirmed_pending = register("wartet@example.invalid")
    age(confirmed_pending, retention.UNCONFIRMED_DAYS + 1, confirmed=True)  # still within 183 days
    rejected_old = register("abgelehnt@example.invalid")
    age(rejected_old, retention.UNAPPROVED_DAYS + 1, confirmed=True)
    Patient.objects.filter(pk=rejected_old.pk).update(status=Patient.Status.REJECTED)
    blocked_old = register("gesperrt@example.invalid")
    age(blocked_old, retention.UNAPPROVED_DAYS + 1, confirmed=True)
    Patient.objects.filter(pk=blocked_old.pk).update(status=Patient.Status.BLOCKED)
    approved_old = register("freigegeben@example.invalid")
    with django_capture_on_commit_callbacks(execute=True):
        patients.approve(approved_old, by=None)
    age(approved_old, retention.UNAPPROVED_DAYS + 1, confirmed=True)
    practice = Patient.objects.create(
        first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2), source=Patient.Source.PRACTICE
    )
    Patient.objects.filter(pk=practice.pk).update(created_at=timezone.now() - timedelta(days=400))

    assert retention.purge_stale_registrations(dry_run=True) == retention.PurgeRun(unconfirmed=1, unapproved=1)
    assert Patient.objects.count() == 7

    assert retention.purge_stale_registrations() == retention.PurgeRun(unconfirmed=1, unapproved=1)
    left = set(Patient.objects.values_list("pk", flat=True))
    assert left == {unconfirmed_new.pk, confirmed_pending.pk, blocked_old.pk, approved_old.pk, practice.pk}
    assert not User.objects.filter(email__in=["alt@example.invalid", "abgelehnt@example.invalid"]).exists()


def test_purge_keeps_registration_with_appointment_history():
    service = Service.objects.create(title="Sprechstunde", duration_minutes=20)
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(0, 0), end=time(23, 59))
    patient = register("termin@example.invalid")
    patient.status = Patient.Status.APPROVED
    patient.approved_at = timezone.now()
    patient.save()
    start = local_dt(timezone.localdate() + timedelta(days=2), time(9, 0))
    booking.request_appointment(patient, service, start)
    Patient.objects.filter(pk=patient.pk).update(status=Patient.Status.REJECTED, approved_at=None)
    age(patient, retention.UNAPPROVED_DAYS + 1)
    assert retention.purge_stale_registrations() == retention.PurgeRun()
    assert Patient.objects.filter(pk=patient.pk).exists()


def test_admin_links_to_the_legal_pages(client, settings):
    body = client.get(reverse("wagtailadmin_login")).content.decode()
    for path in ("/impressum", "/datenschutz", "/rechtliches"):
        assert f'href="{settings.FRONTEND_BASE_URL}{path}"' in body
    lead = get_user_model().objects.create_user("dr.linden@example.invalid", PASSWORD)
    lead.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    client.force_login(lead)
    assert f"{settings.FRONTEND_BASE_URL}/rechtliches" in client.get(reverse("wagtailadmin_home")).content.decode()


def _finish_go_live():
    LegalPage.objects.update(
        reviewed_at=date(2026, 12, 22), sections=[("section", {"heading": "Anbieter", "text": "Beispielweg 1"})]
    )
    for text in Text.objects.filter(key__in=("brand.name", "brand.doctor_name"), language="de"):
        text.value, text.edited_by_practice = "Praxis am Park", True
        text.save()


def test_unreviewed_legal_pages_banner_when_public(client, settings):
    lead, reception = (
        get_user_model().objects.create_user(f"{n}@example.invalid", PASSWORD) for n in ("lead", "empfang")
    )
    lead.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    reception.groups.add(Group.objects.get(name=EMPFANG))

    def banner(user):
        client.force_login(user)
        return 'data-testid="go-live-warning"' in client.get(reverse("wagtailadmin_home")).content.decode()

    settings.PRACTICE_NAME = "Praxis am Park"
    settings.SITE_PUBLIC = False
    assert not banner(lead)
    settings.SITE_PUBLIC = True
    assert banner(lead) and not banner(reception)
    _finish_go_live()
    assert not banner(lead)


def test_deploy_check_requires_real_practice_names(settings):
    _finish_go_live()
    settings.PRACTICE_NAME = "Praxis am Park"
    assert practice_names_entered() == []
    settings.PRACTICE_NAME = "Praxis Beispiel"  # value of .env.prod.example
    assert [e.id for e in practice_names_entered()] == ["cms.E003"]
    settings.PRACTICE_NAME = "Praxis am Park"
    Text.objects.filter(key="brand.name").update(edited_by_practice=False)
    assert [e.id for e in practice_names_entered()] == ["cms.E004"]
