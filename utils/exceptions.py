# utils/exceptions.py

import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler providing consistent error response format:
    {
        "error": {
            "code": "ERROR_CODE",
            "message": "Human-readable message",
            "details": { ... }  // optional
        }
    }
    """
    # Convert Django ValidationError to DRF ValidationError
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, "message_dict"):
            data = exc.message_dict
        else:
            data = {"non_field_errors": exc.messages}
        return Response(
            {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid input data.",
                    "details": data,
                }
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Call DRF's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        error_code = _get_error_code(response.status_code)
        error_message = _get_error_message(response.status_code)

        # Format the response
        custom_response_data = {
            "error": {
                "code": error_code,
                "message": error_message,
                "details": response.data,
            }
        }
        response.data = custom_response_data
    else:
        # Unhandled exception — log it and return 500
        logger.exception(f"Unhandled exception: {exc}", exc_info=exc)
        response = Response(
            {
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred. Please try again later.",
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response


def _get_error_code(status_code):
    codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        429: "THROTTLED",
    }
    return codes.get(status_code, "ERROR")


def _get_error_message(status_code):
    messages = {
        400: "The request was invalid.",
        401: "Authentication credentials were not provided or are invalid.",
        403: "You do not have permission to perform this action.",
        404: "The requested resource was not found.",
        405: "This HTTP method is not allowed.",
        409: "A conflict occurred with the current state of the resource.",
        429: "Request was throttled. Try again later.",
    }
    return messages.get(status_code, "An error occurred.")
