from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


class BusinessError(APIException):
    """Domain rule violation. Returns HTTP 400 with a readable message."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "This action is not allowed."
    default_code = "business_error"


def api_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        detail = getattr(exc, "message_dict", None) or getattr(exc, "messages", [str(exc)])
        exc = ValidationError(detail=detail)
    elif isinstance(exc, IntegrityError):
        return Response(
            {"detail": "The operation conflicts with existing data.", "code": "integrity_error"},
            status=status.HTTP_409_CONFLICT,
        )

    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, list):
        message = data[0] if data else "Request failed."
    elif isinstance(data, dict):
        message = data.get("detail") or data.get("non_field_errors") or next(iter(data.values()), "Request failed.")
        if isinstance(message, (list, dict)):
            message = next(iter(message.values()), message) if isinstance(message, dict) else message[0]
    else:
        message = str(data)

    response.data = {
        "detail": str(message),
        "code": getattr(exc, "default_code", "error"),
        "errors": data if isinstance(data, (dict, list)) else {},
    }
    return response
