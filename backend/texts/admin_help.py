"""Help in the practice admin: which help topic belongs to which admin screen.

Topic texts live in the text catalog (ADR 0006) as ``admin.help.<topic>.title`` and
``admin.help.<topic>.body``; the practice can edit them under "Website texts". The handbook shows
every topic in ``HANDBOOK`` order. ``topic_for`` picks the topic for an admin URL: the help panel
(F1 or the "?" button) asks for it with the current path.
"""

from urllib.parse import parse_qs, urlsplit

from django.urls import Resolver404, resolve

GENERAL = "general"

# Screen -> topic. Keys: "<url name>", "<url name>?status=<value>" for a filtered listing,
# "<url name>/<model name>" for settings pages and "<namespace>:*" for every view of a viewset.
ADMIN_HELP: dict[str, str] = {
    "wagtailadmin_home": "home",
    "appointments_calendar": "calendar",
    "appointments_day_list": "calendar",
    "appointments:index?status=requested": "requests",
    "appointments:*": "appointments",
    "patients:index?status=pending": "registrations",
    "patients_erase": "erasure",
    "patients:*": "patients",
    "notifications_news": "news",
    "messages:*": "messages",
    "notifications_calls": "calls",
    "wagtailsettings:edit/messagesettings": "message_settings",
    "wagtailsettings:edit/contactsettings": "messages",
    "texts:*": "texts",
    "service:*": "services",
    "weeklywindow:*": "hours",
    "closure:*": "hours",
    "specialhours:*": "hours",
    "recurringblock:*": "hours",
    "wagtailsettings:edit/schedulesettings": "rules",
    "wagtailsettings:edit/sitecontent": "website",
    "wagtailsettings:edit/practicecontact": "website",
    "wagtailsettings:edit/appearance": "website",
    "wagtailsettings:edit/firstvisit": "website",
    "wagtailsnippets_cms_faqitem:*": "website",
    "wagtailsnippets_cms_legalpage:*": "legal",
    "wagtailusers_users:*": "team",
    "appointments_statistics": "statistics",
    "login_report": "logins",
    "staff_2fa_setup": "two_factor",
    "admin_handbook": "handbook",
}

# Handbook chapters, in reading order (every topic except the handbook itself).
HANDBOOK: list[str] = [
    "home",
    "requests",
    "appointments",
    "calendar",
    "registrations",
    "patients",
    "erasure",
    "news",
    "messages",
    "calls",
    "message_settings",
    "services",
    "hours",
    "rules",
    "website",
    "legal",
    "texts",
    "team",
    "two_factor",
    "statistics",
    "logins",
    GENERAL,
]


def topic_for(path: str) -> str:
    """Help topic for an admin URL such as ``/cms/appointments/?status=requested``."""
    parts = urlsplit(path)
    try:
        match = resolve(parts.path)
    except Resolver404:
        return GENERAL
    view = match.view_name
    status = parse_qs(parts.query).get("status", [""])[0]
    candidates = []
    if status:
        candidates.append(f"{view}?status={status}")
    if "model_name" in match.kwargs:
        candidates.append(f"{view}/{match.kwargs['model_name'].lower()}")
    candidates.append(view)
    if match.namespace:
        candidates.append(f"{match.namespace}:*")
    return next((ADMIN_HELP[c] for c in candidates if c in ADMIN_HELP), GENERAL)


def title_key(topic: str) -> str:
    return f"admin.help.{topic}.title"


def body_key(topic: str) -> str:
    return f"admin.help.{topic}.body"
