import logging
from smtplib import SMTPAuthenticationError, SMTPException, SMTPRecipientsRefused, SMTPSenderRefused

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from wagtail import hooks

from operations.jobs import MAIL, record_success
from practice.admin_ui import CountedMenuItem

from . import calls, live
from .models import MessageSettings
from .secrets import UnreadablePassword

logger = logging.getLogger(__name__)

CALLS_PERMISSION = "notifications.handle_calltask"
# Free mailboxes for private use: their providers offer no data processing agreement (Art. 28 DSGVO).
PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "outlook.de", "hotmail.com", "hotmail.de", "live.de",
    "gmx.de", "gmx.net", "web.de", "yahoo.com", "yahoo.de", "icloud.com", "t-online.de", "freenet.de",
}  # fmt: skip


def _require_staff(request) -> None:
    if not request.user.has_perm(live.STAFF_PERMISSION):
        raise PermissionDenied


def counts_view(request):
    _require_staff(request)
    return JsonResponse(live.counts(request.user))


def news_view(request):
    _require_staff(request)
    entries = live.news(request.user)
    live.mark_seen(request.user)
    return render(request, "notifications/admin/news.html", {"entries": entries})


def calls_view(request):
    if not request.user.has_perm(CALLS_PERMISSION):
        raise PermissionDenied
    context = {"calls": calls.open_calls(), "done": calls.done_today(), "reminders_on": reminder_calls_on()}
    return render(request, "notifications/admin/calls.html", context)


def reminder_calls_on() -> bool:
    return MessageSettings.load().reminder_calls


@require_POST
def call_action(request, key, action):
    actions = {"done": calls.finish, "reopen": calls.reopen}
    if action not in actions or not request.user.has_perm(CALLS_PERMISSION):
        raise PermissionDenied
    if not actions[action](key, by=request.user):
        messages.info(request, _("Nothing changed: somebody else has already dealt with this call."))
    return redirect("notifications_calls")


@hooks.register("register_admin_urls")
def register_notification_urls():
    return [
        path("notifications/", news_view, name="notifications_news"),
        path("notifications/counts/", counts_view, name="notifications_counts"),
        path("calls/", calls_view, name="notifications_calls"),
        path("calls/<str:key>/<str:action>/", call_action, name="notifications_call_action"),
    ]


class NewsMenuItem(CountedMenuItem):
    live_key = "unseen"

    def is_shown(self, request):
        return request.user.has_perm(live.STAFF_PERMISSION)

    def get_count(self, request) -> int:
        return live.unseen_count(request.user)


@hooks.register("register_admin_menu_item")
def register_news_menu_item():
    return NewsMenuItem(_("News"), reverse("notifications_news"), icon_name="info-circle", order=98)


class CallsMenuItem(CountedMenuItem):
    live_key = "calls"

    def is_shown(self, request):
        return request.user.has_perm(CALLS_PERMISSION)

    def get_count(self, request) -> int:
        return calls.open_count()


@hooks.register("register_admin_menu_item")
def register_calls_menu_item():
    return CallsMenuItem(_("Call list"), reverse("notifications_calls"), icon_name="mobile-alt", order=109)


def _mail_problem(error: Exception):
    """What to check; the answer of the mail server may contain addresses and is never shown."""
    if isinstance(error, SMTPAuthenticationError):
        return _("The mail server refused the user name or the password. Google needs an app password.")
    if isinstance(error, UnreadablePassword):
        return _("The stored password can no longer be read. Please enter it again.")
    if isinstance(error, SMTPSenderRefused | SMTPRecipientsRefused):
        return _("The mail server refused the sender address or the recipient.")
    if isinstance(error, SMTPException):
        return _("The mail server refused the e-mail.")
    return _("The mail server cannot be reached. Check its name and the connection.")


def _send_test_mail(request) -> None:
    address = request.user.email
    try:
        send_mail(
            _("Test e-mail of the practice website"),
            _("This e-mail arrived: the website can send e-mails with the current settings."),
            None,
            [address],
        )
    except Exception as error:  # noqa: BLE001 - the settings are saved; the page says what to check
        logger.warning("test e-mail not sent: %s", type(error).__name__)
        text = _("The test e-mail could not be sent. %(problem)s") % {"problem": _mail_problem(error)}
        messages.error(request, text)
        return
    record_success(MAIL)
    messages.success(request, _("The test e-mail was sent to %(address)s.") % {"address": address})


@hooks.register("after_edit_setting")
def check_mailbox(request, instance):
    if not isinstance(instance, MessageSettings):
        return
    domain = instance.from_address.rpartition("@")[2].lower()
    if instance.provider != MessageSettings.Provider.SERVER and domain in PERSONAL_DOMAINS:
        messages.warning(
            request,
            _(
                "This looks like a personal mailbox. For e-mails to patients the practice needs a data processing "
                "agreement with the provider, which personal mailboxes usually do not include."
            ),
        )
    if "send_test" in request.POST:
        _send_test_mail(request)


@hooks.register("insert_global_admin_css")
def app_manifest_link():
    return format_html(
        '<link rel="manifest" href="/cms-app/manifest.webmanifest"><meta name="theme-color" content="#356653">'
    )


@hooks.register("insert_global_admin_js")
def live_notifications_script():
    return format_html(
        '<script src="{}" data-counts-url="{}" data-news-url="{}" data-app-name="{}" defer></script>',
        static("notifications/admin-live.js"),
        reverse("notifications_counts"),
        reverse("notifications_news"),
        _("Practice administration"),
    )
