"""Practice admin: staff login report, two-factor pages and 2FA reset (Praxisleitung only)."""

import ipaddress
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.admin.widgets.button import Button
from wagtail.log_actions import log

from . import two_factor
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


def can_reset_2fa(request_user, target) -> bool:
    return (
        request_user.has_perm("accounts.change_user")
        and target.pk != request_user.pk
        and (request_user.is_superuser or not target.is_superuser)
    )


def reset_2fa_view(request, pk):
    target = get_object_or_404(get_user_model(), pk=pk)
    if not can_reset_2fa(request.user, target):
        raise PermissionDenied
    if request.method == "POST":
        two_factor.reset_devices(target)
        log(instance=target, action="accounts.2fa_reset", user=request.user)
        messages.success(request, _("Two-factor login of %(name)s has been reset.") % {"name": target.get_full_name()})
        return redirect("wagtailusers_users:index")
    return render(request, "accounts/2fa/reset_confirm.html", {"target": target})


@hooks.register("register_admin_urls")
def register_account_admin_urls():
    return [
        path("reports/logins/", login_report, name="login_report"),
        path("2fa/setup/", two_factor.setup_view, name="staff_2fa_setup"),
        path("2fa/verify/", two_factor.verify_view, name="staff_2fa_verify"),
        path("team-security/<int:pk>/2fa-reset/", reset_2fa_view, name="staff_2fa_reset"),
    ]


@hooks.register("register_user_listing_buttons")
def user_2fa_reset_button(user, request_user):
    if can_reset_2fa(request_user, user) and two_factor.has_confirmed_device(user):
        yield Button(
            _("Reset 2FA"), reverse("staff_2fa_reset", args=[user.pk]), icon_name="key", priority=60
        )


@hooks.register("register_log_actions")
def register_account_log_actions(actions):
    actions.register_action("accounts.2fa_enabled", _("Two-factor login set up"), _("Two-factor login set up"))
    actions.register_action("accounts.2fa_reset", _("Two-factor login reset"), _("Two-factor login reset"))
    actions.register_action("accounts.2fa_backup_code_used", _("Backup code used"), _("Backup code used"))


class LoginReportMenuItem(MenuItem):
    def is_shown(self, request):
        return can_view(request.user)


@hooks.register("register_reports_menu_item")
def register_login_report_menu_item():
    return LoginReportMenuItem(_("Logins"), reverse("login_report"), icon_name="key", order=900)
