"""Website addresses without "#": links in e-mails, robots.txt and sitemap.xml. All data is fictional."""

import re
from pathlib import Path
from xml.etree import ElementTree

import pytest
from django.conf import settings as django_settings

from cms.search_engines import PAGES
from config.site import site_url
from practice.models import Service

pytestmark = pytest.mark.django_db
ROOT = Path(django_settings.BASE_DIR).parent


def test_mail_links_have_no_hash(settings):
    settings.FRONTEND_BASE_URL = "https://praxis.example.invalid"
    assert site_url("/kontakt") == "https://praxis.example.invalid/kontakt"
    assert site_url() == "https://praxis.example.invalid"
    # No template and no code may build an old address around ``site_url``.
    sources = [
        path
        for pattern in ("*.py", "*.txt", "*.html")
        for path in (ROOT / "backend").rglob(pattern)
        if not {".venv", "tests", "__pycache__"} & set(path.parts)
    ]
    assert len(sources) > 100
    assert [str(path) for path in sources if "/#/" in path.read_text(encoding="utf-8")] == []


def test_robots_keeps_search_engines_out_until_go_live(client, settings):
    settings.FRONTEND_BASE_URL = "https://praxis.example.invalid"
    settings.SITE_PUBLIC = False
    response = client.get("/robots.txt")
    assert response["Content-Type"] == "text/plain; charset=utf-8"
    assert response.content.decode().splitlines() == ["User-agent: *", "Disallow: /"]
    assert client.get("/sitemap.xml").status_code == 404

    settings.SITE_PUBLIC = True
    lines = client.get("/robots.txt").content.decode().splitlines()
    assert "Sitemap: https://praxis.example.invalid/sitemap.xml" in lines
    # Search engines run the website themselves and need the API for its texts.
    assert not any(line.startswith("Disallow: /") for line in lines)


def test_sitemap_lists_public_pages_and_bookable_services(client, settings):
    settings.FRONTEND_BASE_URL = "https://praxis.example.invalid"
    settings.SITE_PUBLIC = True
    Service.objects.all().delete()
    shown = Service.objects.create(title="Beratung")
    hidden = Service.objects.create(title="Alt", is_active=False)
    response = client.get("/sitemap.xml")
    assert response["Content-Type"] == "application/xml; charset=utf-8"
    found = [e.text for e in ElementTree.fromstring(response.content).findall(".//{*}loc")]
    assert found[0] == "https://praxis.example.invalid/"
    assert "https://praxis.example.invalid/kontakt" in found
    assert f"https://praxis.example.invalid/leistungen/{shown.pk}" in found
    assert f"https://praxis.example.invalid/leistungen/{hidden.pk}" not in found
    assert not any("patient/" in url or "anmelden" in url for url in found)


def test_sitemap_matches_the_pages_of_the_website():
    """Pages with a description in routes.ts are the ones search engines may index."""
    source = (ROOT / "frontend" / "src" / "router" / "routes.ts").read_text(encoding="utf-8")
    described = re.findall(r"path: '([^']*)',\s*component: [^\n]*\n\s*meta: \{[^}]*descriptionKey", source)
    assert sorted(f"/{path}" for path in described if ":" not in path) == sorted(PAGES)
