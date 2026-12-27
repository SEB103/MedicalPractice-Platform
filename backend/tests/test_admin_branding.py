"""Practice branding and readable values in the admin. All people are fictional."""

from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from accounts.roles import EMPFANG
from cms.admin_branding import (
    DARK_SURFACES,
    accent_css,
    admin_accent,
    admin_accent_dark,
    contrast,
    contrast_with_white,
)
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
    assert accent_css("#356653", "#9fd1ba").startswith(":root{--w-color-secondary-hue:156.7")


@pytest.mark.parametrize(
    "appearance",
    [
        Appearance(palette="waldgruen"),
        Appearance(palette="pflaume"),
        Appearance(palette="stahlblau"),
        Appearance(palette="custom", custom_primary="#1F3A60"),
        Appearance(palette="custom", custom_primary="#000000"),
        Appearance(palette="custom", custom_primary="#B00020"),
        Appearance(palette="custom", custom_primary="#9FD1BA"),  # too light for buttons: falls back
    ],
    ids=lambda a: f"{a.palette}-{a.custom_primary}",
)
def test_links_are_readable_in_light_and_dark_mode(appearance):
    light, dark = admin_accent(appearance), admin_accent_dark(appearance)
    assert contrast(light, "#ffffff") >= 4.5
    for surface in DARK_SURFACES:
        assert contrast(dark, surface) >= 4.5
    # Buttons keep the light-mode accent in both modes (white label); links and outlines get the dark shade.
    css = accent_css(light, dark)
    assert f".w-theme-dark{{--w-color-text-link-default:{dark};" in css
    assert f"@media (prefers-color-scheme:dark){{.w-theme-system{{--w-color-text-link-default:{dark};" in css


@pytest.mark.two_factor
def test_two_factor_page_uses_the_practice_colour(client):
    Appearance.objects.filter(pk=Appearance.load().pk).update(palette="pflaume")
    user = get_user_model().objects.create_user("praxis@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    client.force_login(user)
    html = client.get(reverse("staff_2fa_setup")).content.decode()
    assert "--w-color-secondary-hue:301.9" in html
    assert "admin-live.js" not in html and "admin-help.js" not in html  # no admin scripts before the second factor
