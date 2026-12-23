"""Uniform API error envelope: ``{"code": str, "message": str, "fields": dict}`` (see ADR 0003).

Messages are interface texts (``errors.api.<code>``, ADR 0006) in the visitor's language.
"""

from rest_framework import exceptions, status
from rest_framework.views import exception_handler

from texts.catalog import t


class TextAPIException(exceptions.APIException):
    """An API error whose message is the text ``errors.api.<default_code>``."""

    def __init__(self, detail=None, code=None):
        super().__init__(detail if detail is not None else t(f"errors.api.{self.default_code}"), code)


class InvalidCredentials(TextAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "invalid_credentials"


class InvalidToken(TextAPIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "invalid_token"


class AccountExists(TextAPIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "account_exists"


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, exceptions.ValidationError):
        data = response.data
        fields = data if isinstance(data, dict) else {"non_field_errors": data}
        body = {"code": "validation_error", "message": t("errors.api.validation_error"), "fields": fields}
    elif isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        body = {"code": "not_authenticated", "message": t("errors.api.not_authenticated"), "fields": {}}
    else:
        detail = getattr(exc, "detail", "")
        body = {
            "code": getattr(exc, "default_code", "error"),
            "message": str(detail),
            "fields": {},
        }
    response.data = body
    return response
