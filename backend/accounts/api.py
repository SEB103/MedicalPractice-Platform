"""Authentication and profile endpoints under /api/v1/ (see ADR 0003)."""

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from config.api_errors import AccountExists, InvalidCredentials, InvalidToken
from config.language import HEADER, site_language, supported
from config.site import site_url
from patients import invitations, services
from texts.catalog import t

from .authentication import SessionAuthentication401
from .mail import send_account_mail, send_email_change, send_verification
from .serializers import (
    AccountDeleteSerializer,
    EmailChangeConfirmSerializer,
    EmailChangeSerializer,
    EmailVerificationSerializer,
    InvitationAcceptSerializer,
    InvitationSerializer,
    InvitationTokenSerializer,
    LoginSerializer,
    MeSerializer,
    MeUpdateSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetSerializer,
    PatientMeSerializer,
    RegisterSerializer,
)
from .tokens import email_verification_token

REGISTRATION_RECEIVED = {"detail": "registration_received"}
RESET_REQUESTED = {"detail": "password_reset_requested"}
VERIFICATION_SENT = {"detail": "verification_sent"}
EMAIL_CHANGE_REQUESTED = {"detail": "email_change_requested"}


def _user_from_uid(uid: str):
    User = get_user_model()
    try:
        return User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (ValueError, TypeError, OverflowError, User.DoesNotExist) as error:
        raise InvalidToken() from error


def remember_language(user, request) -> None:
    """Store the website language the patient signed in with (for e-mails), if the request says."""
    language = supported(request.headers.get(HEADER))
    if language and user.language != language:
        user.language = language
        user.save(update_fields=["language"])


def _set_password(user, password: str) -> None:
    form = SetPasswordForm(user, {"new_password1": password, "new_password2": password})
    if not form.is_valid():
        raise ValidationError({"new_password": form.errors.get("new_password2", [])})
    form.save()


class AnonymousCsrfView(APIView):
    """Public POST endpoint that still enforces CSRF (DRF skips it for anonymous users)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        SessionAuthentication401().enforce_csrf(request)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response({"detail": "ok"})


class RegisterView(AnonymousCsrfView):
    @extend_schema(request=RegisterSerializer, responses={202: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        data.pop("privacy_accepted")
        # Same answer whether or not the e-mail is already registered (no account enumeration).
        services.register_from_website(**data, language=site_language(request))
        return Response(REGISTRATION_RECEIVED, status=status.HTTP_202_ACCEPTED)


class LoginView(AnonymousCsrfView):
    @extend_schema(request=LoginSerializer, responses={200: MeSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request._request,
            username=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        if user is None:
            raise InvalidCredentials()
        login(request._request, user)
        remember_language(user, request)
        return Response(MeSerializer(user).data)


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetView(AnonymousCsrfView):
    @extend_schema(request=PasswordResetSerializer, responses={202: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        form = PasswordResetForm(data=serializer.validated_data)
        if form.is_valid():
            form.save(
                request=request._request,
                subject_template_name="accounts/password_reset_subject.txt",
                email_template_name="accounts/password_reset_email.txt",
                from_email=settings.DEFAULT_FROM_EMAIL,
                extra_email_context={"site_url": site_url()},
            )
        return Response(RESET_REQUESTED, status=status.HTTP_202_ACCEPTED)


class PasswordResetConfirmView(AnonymousCsrfView):
    @extend_schema(request=PasswordResetConfirmSerializer, responses={204: None})
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = _user_from_uid(data["uid"])
        if not default_token_generator.check_token(user, data["token"]):
            raise InvalidToken()
        _set_password(user, data["new_password"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerifyEmailView(AnonymousCsrfView):
    """Confirm the account address with the one-time link from the registration e-mail."""

    @extend_schema(request=EmailVerificationSerializer, responses={204: None})
    def post(self, request):
        serializer = EmailVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = _user_from_uid(serializer.validated_data["uid"])
        if not email_verification_token.check_token(user, serializer.validated_data["token"]):
            raise InvalidToken()
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


def _invitation_error(error: invitations.InvitationError):
    return AccountExists() if isinstance(error, invitations.AccountExists) else InvalidToken()


class InvitationView(AnonymousCsrfView):
    """Which address an invitation link is for (nothing else about the patient).

    A POST keeps the token out of web server access logs.
    """

    @extend_schema(request=InvitationTokenSerializer, responses={200: InvitationSerializer})
    def post(self, request):
        serializer = InvitationTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            patient = invitations.patient_for_token(serializer.validated_data["token"])
        except invitations.InvitationError as error:
            raise _invitation_error(error) from error
        return Response(InvitationSerializer({"email": patient.email}).data)


class InvitationAcceptView(AnonymousCsrfView):
    @extend_schema(request=InvitationAcceptSerializer, responses={200: MeSerializer})
    def post(self, request):
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            user = invitations.accept_invitation(
                data["token"],
                data["password"],
                site_language(request),
                reminders_consent=data["reminders_consent"],
                phone_reminders_consent=data["phone_reminders_consent"],
            )
        except invitations.InvitationError as error:
            raise _invitation_error(error) from error
        except DjangoValidationError as error:
            raise ValidationError({"password": list(error.messages)}) from error
        login(request._request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
        return Response(MeSerializer(user).data)


class AccountThrottledView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class ResendVerificationView(AccountThrottledView):
    @extend_schema(request=None, responses={202: OpenApiTypes.OBJECT})
    def post(self, request):
        if request.user.email_verified_at is None:
            send_verification(request.user)
        return Response(VERIFICATION_SENT, status=status.HTTP_202_ACCEPTED)


def _check_patient_password(user, password: str) -> None:
    """Changes of the account itself need the password again and are refused for staff accounts."""
    if services.is_staff_account(user):
        raise PermissionDenied(t("errors.api.staff_account"))
    if not user.check_password(password):
        raise ValidationError({"password": [t("errors.api.wrong_password")]})


class EmailChangeView(AccountThrottledView):
    @extend_schema(request=EmailChangeSerializer, responses={202: OpenApiTypes.OBJECT})
    def post(self, request):
        """Send a confirmation link to the new address; the old one stays valid until it is opened."""
        serializer = EmailChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, new_email = request.user, serializer.validated_data["new_email"]
        _check_patient_password(user, serializer.validated_data["password"])
        if new_email == user.email:
            raise ValidationError({"new_email": [t("errors.api.same_email")]})
        # Same answer whether or not another account uses the address (no account enumeration).
        if not get_user_model().objects.filter(email__iexact=new_email).exists():
            send_email_change(user, new_email)
        return Response(EMAIL_CHANGE_REQUESTED, status=status.HTTP_202_ACCEPTED)


class EmailChangeConfirmView(AnonymousCsrfView):
    """Open the link from the new mailbox, also on a device that is not signed in."""

    @extend_schema(request=EmailChangeConfirmSerializer, responses={204: None})
    def post(self, request):
        serializer = EmailChangeConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not services.confirm_email_change(serializer.validated_data["token"]):
            raise InvalidToken()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordChangeView(AccountThrottledView):
    @extend_schema(request=PasswordChangeSerializer, responses={204: None})
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["current_password"]):
            raise ValidationError({"current_password": [t("errors.api.wrong_password")]})
        with transaction.atomic():
            _set_password(user, serializer.validated_data["new_password"])
            send_account_mail(user.email, "password_changed", language=user.language)
        # Keeps this session; sessions on other devices no longer match the password hash.
        update_session_auth_hash(request._request, user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: MeSerializer})
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    @extend_schema(request=MeUpdateSerializer, responses={200: MeSerializer})
    def patch(self, request):
        """Update contact data and reminders (patients) and the language of e-mails (any account)."""
        data = dict(request.data)
        language = MeUpdateSerializer(data={"language": data.pop("language")}) if "language" in data else None
        if language is not None:
            language.is_valid(raise_exception=True)
        patient = getattr(request.user, "patient", None) if hasattr(request.user, "patient") else None
        serializer = None
        if data:
            if patient is None:
                raise NotFound(t("errors.api.no_patient_profile"))
            serializer = PatientMeSerializer(patient, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            if serializer is not None:
                serializer.save()
            if language is not None:
                request.user.language = language.validated_data["language"]
                request.user.save(update_fields=["language"])
        return Response(MeSerializer(request.user).data)


class AccountDeleteView(AccountThrottledView):
    @extend_schema(request=AccountDeleteSerializer, responses={204: None})
    def post(self, request):
        """Delete the patient's own website account (the practice keeps an approved patient's record)."""
        serializer = AccountDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        _check_patient_password(user, serializer.validated_data["password"])
        services.delete_own_account(user)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)
