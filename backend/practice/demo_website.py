"""Fictional practice name and website texts for development and browser-test databases only.

A real installation starts with neutral texts; the practice enters its own (setup checklist).
"""

from cms.models import SiteContent
from texts.models import Text

BRAND = {"brand.name": "Praxis Linden", "brand.doctor_name": "Dr. Anna Linden"}
SITE = {
    "specialty": "Hausärztliche Medizin",
    "hero_eyebrow": "Fiktive Demonstrationspraxis",
    "hero_lead": "Medizin, die sich Zeit nimmt.",
    "hero_emphasis": "Für Sie.",
    "intro": "Persönliche hausärztliche Betreuung mit klarer Organisation. Alle Angaben sind erfunden.",
}
VALUES = [
    ("schedule", "Zeit", "Raum für Ihre Fragen und ein ruhiges Gespräch."),
    ("handshake", "Vertrauen", "Eine feste Ansprechpartnerin für Ihre Anliegen."),
    ("event_available", "Klarheit", "Termine online anfragen und im Blick behalten."),
]
ABOUT = ("Zuhören gehört zur Medizin", "Dr. Anna Linden ist eine erfundene Ärztin für diese Demonstration.")


def seed_demo_website() -> None:
    """Never overwrites texts somebody has already edited."""
    for key, value in BRAND.items():
        for text in Text.objects.filter(key=key, edited_by_practice=False):
            text.value, text.edited_by_practice = value, True
            text.save()  # not update(): the changed timestamp tells the website to reload the texts
    site = SiteContent.load()
    if site.hero_lead or site.intro or site.about:
        return
    for field, value in SITE.items():
        setattr(site, field, value)
    site.values = [("value", {"icon": icon, "title": title, "text": text}) for icon, title, text in VALUES]
    site.about = [("section", {"heading": ABOUT[0], "paragraphs": [ABOUT[1]]})]
    site.save()
