"""Public, data-free files that make the practice admin installable as an app (scope ``/cms/``)."""

from django.http import HttpResponse, JsonResponse
from django.templatetags.static import static
from django.urls import path
from django.utils.translation import gettext as _

# No fetch handler and no cache: patient data shown in the admin must never be stored by the browser.
SERVICE_WORKER = """self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(self.clients.openWindow("/cms/notifications/"));
});
"""


def manifest(request):
    data = {
        "name": _("Practice administration"),
        "short_name": _("Practice"),
        "start_url": "/cms/",
        "scope": "/cms/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#356653",
        "icons": [
            {"src": static(f"notifications/icon-{size}.png"), "sizes": f"{size}x{size}", "type": "image/png"}
            for size in (192, 512)
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


def service_worker(request):
    response = HttpResponse(SERVICE_WORKER, content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/cms/"
    response["Cache-Control"] = "no-cache"
    return response


urlpatterns = [
    path("manifest.webmanifest", manifest, name="admin_app_manifest"),
    path("sw.js", service_worker, name="admin_app_service_worker"),
]
