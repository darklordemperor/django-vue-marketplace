"""Pure domain exception hierarchy independent of HTTP or Django ORM."""

from typing import Any


class DomainError(Exception):
    """Base error for business rule violations."""

    code: str = "domain_error"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        self.details = details or {}


class ValidationDomainError(DomainError):
    """Raised when domain invariants or field constraints fail."""

    code = "validation_error"


class AuthenticationDomainError(DomainError):
    """Raised when credentials or session tokens are invalid."""

    code = "authentication_failed"


class PermissionDeniedDomainError(DomainError):
    """Raised when an actor lacks role or tenant ownership permission."""

    code = "permission_denied"


class NotFoundDomainError(DomainError):
    """Raised when a requested aggregate cannot be located."""

    code = "not_found"


class ExternalServiceDomainError(DomainError):
    """Raised when a service this feature depends on is unreachable or refuses the request."""

    code = "external_service_error"


class ConflictDomainError(DomainError):
    """Raised on duplicate uniqueness, version conflict, or insufficient stock."""

    code = "conflict"
