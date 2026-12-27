"""Public contact form: POST /api/v1/contact/ (off by default, see ``ContactSettings``)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from accounts.api import AnonymousCsrfView
from config.api_errors import TextAPIException
from texts.catalog import t

from . import services
from .models import ContactMessage, ContactSettings

MESSAGE_RECEIVED = {"detail": "message_received"}


class TooManyMessages(TextAPIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = "too_many_messages"


class ContactMessageSerializer(serializers.ModelSerializer):
    website = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Trap for spam programs: hidden on the website and always empty. Filled = not stored.",
    )

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "topic", "message", "website"]

    def validate(self, data):
        callback = data["topic"] == ContactMessage.Topic.PRESCRIPTION
        errors = {}
        if callback and not data.get("phone"):
            errors["phone"] = [t("errors.api.contact_phone_needed")]
        elif not data.get("phone") and not data.get("email"):
            errors["email"] = [t("errors.api.contact_reply_needed")]
        if not callback and not data.get("message"):
            errors["message"] = [t("common.field.required")]
        if errors:
            raise serializers.ValidationError(errors)
        return data


class ContactView(AnonymousCsrfView):
    """Message of a visitor to the practice; only staff can read it afterwards."""

    throttle_scope = "contact"

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not ContactSettings.load().enabled:
            raise NotFound()

    def check_throttles(self, request):
        """Counted in ``post`` once the input is valid: correcting a typing error costs no attempt."""

    def throttled(self, request, wait):
        raise TooManyMessages()

    @extend_schema(
        request=ContactMessageSerializer,
        responses={202: OpenApiTypes.OBJECT, 404: OpenApiResponse(description="The form is switched off")},
    )
    def post(self, request):
        serializer = ContactMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        super().check_throttles(request)
        data = serializer.validated_data
        if not data.get("website"):
            services.receive(
                name=data["name"],
                email=data.get("email", ""),
                phone=data.get("phone", ""),
                topic=data["topic"],
                message=data.get("message", ""),
            )
        return Response(MESSAGE_RECEIVED, status=status.HTTP_202_ACCEPTED)
