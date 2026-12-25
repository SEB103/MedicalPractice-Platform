"""Links from e-mails, the admin and files into the patient website."""

from django.conf import settings


def site_url(path: str = "") -> str:
    """Absolute website address of ``path`` ("/impressum"). The only place that knows the hash routing."""
    return f"{settings.FRONTEND_BASE_URL}/#{path}"
