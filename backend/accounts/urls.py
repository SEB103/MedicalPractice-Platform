from django.urls import path

from . import api

urlpatterns = [
    path("auth/csrf/", api.CsrfView.as_view(), name="api-csrf"),
    path("auth/register/", api.RegisterView.as_view(), name="api-register"),
    path("auth/login/", api.LoginView.as_view(), name="api-login"),
    path("auth/logout/", api.LogoutView.as_view(), name="api-logout"),
    path("auth/password-reset/", api.PasswordResetView.as_view(), name="api-password-reset"),
    path(
        "auth/password-reset/confirm/",
        api.PasswordResetConfirmView.as_view(),
        name="api-password-reset-confirm",
    ),
    path("me/", api.MeView.as_view(), name="api-me"),
    path("me/delete/", api.AccountDeleteView.as_view(), name="api-account-delete"),
    path("me/password/", api.PasswordChangeView.as_view(), name="api-password-change"),
    path("me/verify-email/resend/", api.ResendVerificationView.as_view(), name="api-verify-email-resend"),
    path("auth/invitation/", api.InvitationView.as_view(), name="api-invitation"),
    path("auth/invitation/accept/", api.InvitationAcceptView.as_view(), name="api-invitation-accept"),
    path("auth/email/change/", api.EmailChangeView.as_view(), name="api-email-change"),
    path("auth/email/confirm/", api.EmailChangeConfirmView.as_view(), name="api-email-change-confirm"),
    path("auth/verify-email/", api.VerifyEmailView.as_view(), name="api-verify-email"),
]
