"""Public, read-only website content for the Quasar frontend (editorial data only, no patient data).

Texts follow the visitor's language (``?lang=`` or ``X-Language``; see ``cms.localization``)."""

from django.utils import translation
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.language import site_language, supported
from contact.models import ContactSettings
from notifications.models import MessageSettings
from practice.models import ScheduleSettings, Service

from .localization import filled, page_language, pick
from .models import Appearance, FaqItem, FirstVisit, LegalPage, PracticeContact, SiteContent

RENDITIONS = ("width-480", "width-960", "width-1600")


def image_dto(image, caption: str = "") -> dict | None:
    if image is None:
        return None
    renditions = {}
    for spec in RENDITIONS:
        rendition = image.get_rendition(spec)
        renditions[rendition.width] = {
            "url": rendition.url,
            "width": rendition.width,
            "height": rendition.height,
        }
    focal = None
    if image.focal_point_x is not None and image.width and image.height:
        focal = {
            "x_percent": round(image.focal_point_x / image.width * 100, 1),
            "y_percent": round(image.focal_point_y / image.height * 100, 1),
        }
    return {
        "id": image.pk,
        "alt": getattr(image, "description", "") or image.title,
        "caption": caption,
        "renditions": sorted(renditions.values(), key=lambda r: r["width"]),
        "focal_point": focal,
    }


def first_visit_dto(first_visit: FirstVisit) -> dict:
    """Hint for new patients and the blank questionnaire (download only, never uploaded back)."""
    document = first_visit.form_document
    return {
        "hint": pick(first_visit, "hint"),
        "form": {
            "label": pick(first_visit, "form_label"),
            "url": document.url,
            "size_kb": round((document.get_file_size() or 0) / 1024),
        }
        if document is not None
        else None,
    }


def reminders_dto() -> dict:
    """Which reminders the practice uses: the website asks for consent to these only."""
    message_settings, used = MessageSettings.load(), ScheduleSettings.load().reminder_days_before > 0
    return {"email": used and message_settings.reminder_emails, "phone": used and message_settings.reminder_calls}


def sections(stream) -> list[dict]:
    return [{"heading": block.value["heading"], "paragraphs": list(block.value["paragraphs"])} for block in stream]


def faq_dto(item: FaqItem) -> dict:
    """Question and answer always in the same language."""
    if translation.get_language() == "en" and filled(item.question_en) and filled(item.answer_en):
        return {"q": item.question_en, "a": item.answer_en}
    return {"q": item.question, "a": item.answer}


def legal_dto(page: LegalPage) -> dict:
    language = page_language(page)
    suffix = "_en" if language == "en" else ""
    return {
        "language": language,
        "title": getattr(page, f"title{suffix}"),
        "intro": getattr(page, f"intro{suffix}"),
        "sections": [dict(block.value) for block in getattr(page, f"sections{suffix}")],
        "reviewed_at": page.reviewed_at.isoformat() if page.reviewed_at else None,
    }


class ContentView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter("lang", str, enum=["de", "en"], required=False)],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        language = supported(request.query_params.get("lang")) or site_language(request)
        with translation.override(language):
            return Response(self.content(request, language))

    def content(self, request, language: str) -> dict:
        site = SiteContent.load(request_or_site=request)
        contact = PracticeContact.load(request_or_site=request)
        appearance = Appearance.load(request_or_site=request)
        return {
            "language": language,
            "site": {
                "specialty": pick(site, "specialty"),
                "headline": pick(site, "headline"),
                "intro": pick(site, "intro"),
                "hero": {
                    "eyebrow": pick(site, "hero_eyebrow"),
                    "lead": pick(site, "hero_lead"),
                    "emphasis": pick(site, "hero_emphasis"),
                    "note": pick(site, "hero_note"),
                    "image": image_dto(site.hero_image),
                },
                "portrait": image_dto(site.portrait),
                "values": [dict(block.value) for block in pick(site, "values")],
                "about": sections(pick(site, "about")),
                "gallery": [image_dto(block.value["image"], block.value["caption"]) for block in site.gallery],
            },
            "contact": {
                "location_label": pick(contact, "location_label"),
                "address": contact.address,
                "address_verified": contact.address_verified,
                "place_id": contact.place_id,
                "phone": contact.phone,
                "phone_notice": pick(contact, "phone_notice"),
                "email": contact.email,
                "telephone_hours": pick(contact, "telephone_hours"),
                "form_enabled": ContactSettings.load(request_or_site=request).enabled,
            },
            "reminders": reminders_dto(),
            "appearance": {
                "palette": appearance.palette,
                "custom_primary": appearance.custom_primary,
            },
            "first_visit": first_visit_dto(FirstVisit.load(request_or_site=request)),
            "faq": [faq_dto(item) for item in FaqItem.objects.all()],
            "legal": {page.slug: legal_dto(page) for page in LegalPage.objects.all()},
            "services": [
                {
                    "id": str(service.pk),
                    "introduction": pick(service, "introduction"),
                    "sections": sections(pick(service, "sections")),
                    "preparation": [line.strip() for line in pick(service, "preparation").splitlines() if line.strip()],
                }
                for service in Service.objects.filter(is_active=True)
            ],
        }
