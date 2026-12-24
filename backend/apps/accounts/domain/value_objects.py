"""Value objects for accounts & RBAC."""

import re
from dataclasses import dataclass
from enum import StrEnum

from shared_kernel.domain.exceptions import ValidationDomainError

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserRole(StrEnum):
    """Canonical platform roles across buyer, seller, staff, and admin portals."""

    CUSTOMER = "customer"
    SELLER = "seller"
    STAFF = "staff"
    ADMIN = "admin"


@dataclass(frozen=True, slots=True)
class EmailAddress:
    """Normalized lowercase email value object."""

    value: str

    def __init__(self, raw: str) -> None:
        normalized = raw.strip().lower()
        if not normalized or not _EMAIL_PATTERN.match(normalized):
            raise ValidationDomainError("A valid email address is required.")
        object.__setattr__(self, "value", normalized)


@dataclass(frozen=True, slots=True)
class AuthTokens:
    """Issued JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
