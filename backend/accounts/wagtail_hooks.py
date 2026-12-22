"""Practice admin: report of staff logins (Praxisleitung only)."""

import ipaddress
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import render
from django.urls import path, reverse
from django.utils import timezone
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from .models import LoginAttempt

REPORT_DAYS = 30
REPORT_LIMIT = 500


def masked_ip(value: str | None) -> str:
    """Shortened address for display: last IPv4 octet / last 80 IPv6 bits set to zero."""
    if not value:
        return "—"
    address = ipaddress.ip_address(value)
    prefix = 24 if address.version == 4 else 48
    return str(ipaddress.ip_network(f"{value}/{prefix}", strict=False).network_address)


def can_view(user) -> bool:
    return user.has_perm("accounts.view_user")


def login_report(request):
    if not can_view(request.user):
        raise PermissionDenied
    since = timezone.now() - timedelta(days=REPORT_DAYS)
    attempts = (
        LoginAttempt.objects.filter(created_at__gte=since)
        .filter(Q(channel=LoginAttempt.Channel.ADMIN) | Q(user__groups__isnull=False))
        .select_related("user")
        .distinct()[:REPORT_LIMIT]
    )
    rows = [
        {
            "when": attempt.created_at,
            "who": attempt.user.get_full_name() if attempt.user else "—",
            "ok": attempt.succeeded,
            "channel": attempt.get_channel_display(),
            "ip": masked_ip(attempt.ip),
        }
        for attempt in attempts
    ]
    return render(request, "accounts/admin/login_report.html", {"rows": rows, "days": REPORT_DAYS})


@hooks.register("register_admin_urls")
def register_login_report_url():
    return [path("reports/logins/", login_report, name="login_report")]


class LoginReportMenuItem(MenuItem):
    def is_shown(self, request):
        return can_view(request.user)


@hooks.register("register_reports_menu_item")
def register_login_report_menu_item():
    return LoginReportMenuItem("Anmeldungen", reverse("login_report"), icon_name="key", order=900)
