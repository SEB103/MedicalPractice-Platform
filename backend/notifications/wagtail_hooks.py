from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from wagtail import hooks

from practice.admin_ui import CountedMenuItem

from . import live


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


@hooks.register("register_admin_urls")
def register_notification_urls():
    return [
        path("notifications/", news_view, name="notifications_news"),
        path("notifications/counts/", counts_view, name="notifications_counts"),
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


@hooks.register("insert_global_admin_css")
def app_manifest_link():
    return format_html(
        '<link rel="manifest" href="/cms-app/manifest.webmanifest">'
        '<meta name="theme-color" content="#356653">'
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
