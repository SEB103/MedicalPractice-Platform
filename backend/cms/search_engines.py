"""``robots.txt`` and ``sitemap.xml`` of the website. Search engines stay out until ``SITE_PUBLIC=1``.

The reverse proxy sends both addresses to Django (``deployment/caddy/Caddyfile``).
"""

from xml.sax.saxutils import escape

from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.decorators.http import require_safe

from config.site import site_url
from practice.models import Service

# The pages with a ``descriptionKey`` in frontend/src/router/routes.ts (a test compares both lists).
PAGES = [
    "/",
    "/leistungen",
    "/ueber-mich",
    "/praxis",
    "/termine",
    "/kontakt",
    "/patienteninformationen",
    "/hilfe",
    "/rechtliches",
    "/impressum",
    "/datenschutz",
    "/patientendatenschutz",
    "/barrierefreiheit",
]


@require_safe
def robots_txt(request):
    if settings.SITE_PUBLIC:
        # /api/ stays allowed: search engines run the website and need its texts. Pages that must not
        # be indexed say so themselves (noindex); listing them here would keep that from being read.
        lines = ["User-agent: *", "Disallow:", "", f"Sitemap: {site_url('/sitemap.xml')}"]
    else:
        lines = ["User-agent: *", "Disallow: /"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@require_safe
def sitemap_xml(request):
    if not settings.SITE_PUBLIC:
        raise Http404
    services = Service.objects.filter(is_active=True).values_list("pk", flat=True)
    addresses = [site_url(path) for path in [*PAGES, *(f"/leistungen/{pk}" for pk in services)]]
    entries = "".join(f"  <url><loc>{escape(address)}</loc></url>\n" for address in addresses)
    return HttpResponse(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n',
        content_type="application/xml; charset=utf-8",
    )
