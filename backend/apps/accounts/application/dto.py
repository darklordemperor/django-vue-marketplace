"""Application input commands and output result DTOs for accounts."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.accounts.domain.entities import UserAccount
from apps.accounts.domain.value_objects import AuthTokens, UserRole


@dataclass(frozen=True, slots=True)
class RegisterCustomerCommand:
    """Input command to register a new buyer account."""

    email: str
    full_name: str
    password: str
    # Only for trusted callers such as the demo seeder: skips the confirmation email
    email_verified: bool = False


@dataclass(frozen=True, slots=True)
class LoginCommand:
    """Input command to authenticate with email and password."""

    email: str
    password: str


@dataclass(frozen=True, slots=True)
class RefreshTokenCommand:
    """Input command to rotate a refresh token."""

    refresh_token: str


@dataclass(frozen=True, slots=True)
class LogoutCommand:
    """Input command to revoke a refresh token."""

    refresh_token: str


@dataclass(frozen=True, slots=True)
class UserProfileResult:
    """Read-only user representation returned to presentation."""

    id: UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    is_email_verified: bool

    @classmethod
    def from_entity(cls, entity: UserAccount) -> UserProfileResult:
        """Map a pure UserAccount entity to an application DTO."""
        return cls(
            id=entity.id,
            email=entity.email,
            full_name=entity.full_name,
            role=entity.role,
            is_active=entity.is_active,
            created_at=entity.created_at,
            is_email_verified=entity.is_email_verified,
        )


@dataclass(frozen=True, slots=True)
class AuthenticatedSessionResult:
    """Combined user profile and JWT token pair returned on register/login."""

    user: UserProfileResult
    tokens: AuthTokens
