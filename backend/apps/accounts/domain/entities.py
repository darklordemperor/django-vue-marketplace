"""Pure domain entity for platform user accounts."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.accounts.domain.exceptions import InactiveAccountError
from apps.accounts.domain.value_objects import UserRole


@dataclass(frozen=True, slots=True)
class UserAccount:
    """Storage-neutral User entity representing an authenticated actor."""

    id: UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    is_email_verified: bool = False

    def ensure_active(self) -> None:
        """Guard ensuring deactivated users cannot transact or sign in."""
        if not self.is_active:
            raise InactiveAccountError()

    def has_any_role(self, *allowed_roles: UserRole) -> bool:
        """Return True if the user holds at least one of the allowed roles."""
        return self.role in allowed_roles


@dataclass(frozen=True, slots=True)
class ShippingAddress:
    """Saved shipping address owned by a user account."""

    id: UUID
    user_id: UUID
    label: str
    recipient_name: str
    phone: str
    address_line: str
    district: str
    province: str
    postal_code: str
    is_default: bool
    created_at: datetime
    updated_at: datetime
