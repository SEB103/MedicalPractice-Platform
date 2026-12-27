from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from patients.models import Patient
from patients.services import REMINDER_CHANNELS, set_reminders
from texts.catalog import t

MIN_BIRTH_DATE = date(1900, 1, 1)


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    birth_date = serializers.DateField()
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    street = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    postal_code = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    privacy_accepted = serializers.BooleanField()
    reminders_consent = serializers.BooleanField(required=False, default=False)
    phone_reminders_consent = serializers.BooleanField(required=False, default=False)

    def validate_birth_date(self, value):
        if not MIN_BIRTH_DATE <= value <= timezone.localdate():
            raise serializers.ValidationError(t("errors.api.invalid_birth_date"))
        return value

    def validate_privacy_accepted(self, value):
        if value is not True:
            raise serializers.ValidationError(t("errors.api.privacy_notice_required"))
        return value

    def validate(self, attrs):
        candidate = get_user_model()(email=attrs["email"], first_name=attrs["first_name"], last_name=attrs["last_name"])
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)}) from error
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class PatientMeSerializer(serializers.ModelSerializer):
    account_linked = serializers.SerializerMethodField()

    class Meta:
        model = Patient
        fields = [
            "first_name",
            "last_name",
            "birth_date",
            "phone",
            "street",
            "postal_code",
            "city",
            "reminders_enabled",
            "phone_reminders_enabled",
            "status",
            "account_linked",
            "first_visit",
        ]
        read_only_fields = ["first_name", "last_name", "birth_date", "status", "first_visit"]
        extra_kwargs = {
            "reminders_enabled": {"help_text": "true is the consent to reminder e-mails, false withdraws it."},
            "phone_reminders_enabled": {
                "help_text": "true is the consent to reminders by phone or SMS, false withdraws it."
            },
        }

    first_visit = serializers.BooleanField(read_only=True)

    def get_account_linked(self, patient) -> bool:
        return patient.account_linked_at is not None

    @transaction.atomic
    def update(self, patient, validated_data):
        """Switching reminders on or off is the patient's consent or its withdrawal."""
        choices = {
            channel: validated_data.pop(field)
            for channel, (field, _consent, _action) in REMINDER_CHANNELS.items()
            if field in validated_data
        }
        patient = super().update(patient, validated_data)
        for channel, enabled in choices.items():
            set_reminders(patient, enabled, by=patient.user, channel=channel)
        return patient


class MeUpdateSerializer(PatientMeSerializer):
    """``PATCH /me/``: patient contact fields and reminders, plus the account's e-mail language."""

    language = serializers.ChoiceField(choices=settings.LANGUAGES, required=False)

    class Meta(PatientMeSerializer.Meta):
        fields = [*PatientMeSerializer.Meta.fields, "language"]


class MeSerializer(serializers.Serializer):
    email = serializers.EmailField(read_only=True)
    email_verified = serializers.BooleanField(read_only=True)
    language = serializers.ChoiceField(choices=settings.LANGUAGES, read_only=True)
    patient = PatientMeSerializer(read_only=True, allow_null=True)

    def to_representation(self, user):
        return {
            "email": user.email,
            "email_verified": user.email_verified_at is not None,
            "language": user.language,
            "patient": PatientMeSerializer(getattr(user, "patient", None)).data if hasattr(user, "patient") else None,
        }


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)


class EmailChangeSerializer(serializers.Serializer):
    new_email = serializers.EmailField(max_length=254)
    password = serializers.CharField(trim_whitespace=False)

    def validate_new_email(self, value):
        return value.strip().lower()


class EmailChangeConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()


class AccountDeleteSerializer(serializers.Serializer):
    password = serializers.CharField(trim_whitespace=False)


class EmailVerificationSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()


class InvitationSerializer(serializers.Serializer):
    email = serializers.EmailField(read_only=True)


class InvitationTokenSerializer(serializers.Serializer):
    token = serializers.CharField()


class InvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    privacy_accepted = serializers.BooleanField()
    reminders_consent = serializers.BooleanField(required=False, default=False)
    phone_reminders_consent = serializers.BooleanField(required=False, default=False)

    def validate_privacy_accepted(self, value):
        if value is not True:
            raise serializers.ValidationError(t("errors.api.privacy_notice_required"))
        return value


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(trim_whitespace=False)
