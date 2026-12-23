"""Automatic logout of practice staff after inactivity.

Staff sessions end when the browser closes and after ``STAFF_IDLE_TIMEOUT_MINUTES`` without a
request. Background requests (the notification counter polled every minute, the admin app's
service worker and manifest) do not count as activity, otherwise the timeout would never fire.
"""

import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext as _

LAST_ACTIVITY = "staff_last_activity"
WRITE_INTERVAL_SECONDS = 30  # avoid a session write on every single request


def _now() -> float:
    return time.time()


def is_practice_staff(user) -> bool:
    return user.is_authenticated and (user.is_superuser or user.has_perm("wagtailadmin.access_admin"))


def _passive(path: str) -> bool:
    return any(path.startswith(prefix) for prefix in settings.STAFF_IDLE_PASSIVE_PATHS)


def _wants_json(request) -> bool:
    return request.path.startswith("/api/") or "application/json" in request.headers.get("Accept", "")


class StaffIdleTimeoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and is_practice_staff(user):
            now = _now()
            last = request.session.get(LAST_ACTIVITY)
            if last is not None and now - last > settings.STAFF_IDLE_TIMEOUT_MINUTES * 60:
                logout(request)
                if _wants_json(request):
                    return JsonResponse(
                        {"code": "session_expired", "message": _("Session expired. Please sign in again.")},
                        status=401,
                    )
                query = urlencode({"next": request.get_full_path()})
                return redirect(f"{reverse('wagtailadmin_login')}?{query}")
            if not _passive(request.path) and (last is None or now - last > WRITE_INTERVAL_SECONDS):
                request.session[LAST_ACTIVITY] = now
        return self.get_response(request)


@receiver(user_logged_in)
def _start_staff_session(sender, request, user, **kwargs):
    if request is None or not hasattr(request, "session") or not is_practice_staff(user):
        return
    request.session.set_expiry(0)  # ends when the browser is closed
    request.session[LAST_ACTIVITY] = _now()
