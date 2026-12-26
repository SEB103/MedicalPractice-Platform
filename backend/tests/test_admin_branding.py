"""Practice branding and readable values in the admin. All people are fictional."""

from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from accounts.roles import EMPFANG
from cms.admin_branding import accent_css, admin_accent, contrast_with_white
from cms.models import Appearance
from patients import services as patients

pytestmark = pytest.mark.django_db


@pytest.fixture
def reception(client):
    user = get_user_model().objects.create_user("empfang@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    client.force_login(user)
    return user


def test_inspect_shows_dash_and_german_labels(client, reception):
    patient = patients.create_by_staff(
        by=reception, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2)
    )
    html = client.get(reverse("patients:inspect", args=[patient.pk])).content.decode()
    assert ">None<" not in html and "None\n" not in html.split("<main")[1]
    assert "—" in html and "Angelegt am" in html


def test_admin_uses_practice_name_logo_and_colour(client, reception):
    html = client.get(reverse("wagtailadmin_home")).content.decode()
    assert "Praxis Linden · Verwaltung" in html
    assert "data-wagtail-sidebar-branding-logo" in html and "M20 43V15" in html  # leaf logo
    assert "--w-color-secondary-hue:156.7" in html  # Waldgrün #356653

    client.logout()
    login = client.get(reverse("wagtailadmin_login")).content.decode()
    assert "Praxis Linden · Verwaltung" in login and "M20 43V15" in login


@pytest.mark.parametrize("palette", ["waldgruen", "pflaume", "stahlblau"])
def test_palette_colours_keep_white_text_readable(palette):
    accent = admin_accent(Appearance(palette=palette))
    assert contrast_with_white(accent) >= 4.5


def test_custom_colour_falls_back_when_contrast_too_low():
    assert admin_accent(Appearance(palette="custom", custom_primary="#9FD1BA")) == "#356653"
    assert admin_accent(Appearance(palette="custom", custom_primary="#1F3A60")) == "#1f3a60"
    assert accent_css("#356653").startswith(":root{--w-color-secondary-hue:156.7")
