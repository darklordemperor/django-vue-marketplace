"""Centralized DRF exception mapper translating DomainErrors into HTTP envelopes."""

import logging
from typing import Any

from django.db import OperationalError
from psycopg import errors as pg_errors
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from shared_kernel.domain.exceptions import (
    AuthenticationDomainError,
    ConflictDomainError,
    DomainError,
    ExternalServiceDomainError,
    NotFoundDomainError,
    PermissionDeniedDomainError,
    ValidationDomainError,
)

logger = logging.getLogger(__name__)

DOMAIN_STATUS_MAP: list[tuple[type[DomainError], int]] = [
    (ValidationDomainError, status.HTTP_400_BAD_REQUEST),
    (AuthenticationDomainError, status.HTTP_401_UNAUTHORIZED),
    (PermissionDeniedDomainError, status.HTTP_403_FORBIDDEN),
    (NotFoundDomainError, status.HTTP_404_NOT_FOUND),
    (ConflictDomainError, status.HTTP_409_CONFLICT),
    (ExternalServiceDomainError, status.HTTP_502_BAD_GATEWAY),
]


# Someone else held a row too long, or a query passed the time limit. Trying again can work.
BUSY_ERRORS = (pg_errors.LockNotAvailable, pg_errors.DeadlockDetected, pg_errors.QueryCanceled)


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Translate pure DomainError instances and DRF exceptions to a uniform shape."""
    if isinstance(exc, DomainError):
        http_status = status.HTTP_400_BAD_REQUEST
        for err_cls, mapped_status in DOMAIN_STATUS_MAP:
            if isinstance(exc, err_cls):
                http_status = mapped_status
                break
        return Response(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
            status=http_status,
        )

    if isinstance(exc, OperationalError) and isinstance(exc.__cause__, BUSY_ERRORS):
        logger.warning("Database busy: %s", type(exc.__cause__).__name__)
        return Response(
            {
                "error": {
                    "code": "busy_try_again",
                    "message": "The shop is very busy right now. Please try again.",
                    "details": {},
                }
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers={"Retry-After": "2"},
        )

    response = exception_handler(exc, context)
    if response is not None:
        raw_data = response.data
        if isinstance(raw_data, dict) and "detail" in raw_data and len(raw_data) == 1:
            message = str(raw_data["detail"])
            details: dict[str, Any] = {}
        elif isinstance(raw_data, dict):
            message = "Request validation failed."
            details = raw_data
        else:
            message = "Request failed."
            details = {"errors": raw_data}

        response.data = {
            "error": {
                "code": f"http_{response.status_code}",
                "message": message,
                "details": details,
            }
        }
    return response
