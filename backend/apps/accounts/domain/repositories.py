"""Domain repository and token service protocols for accounts."""

from typing import Protocol
from uuid import UUID

from apps.accounts.domain.entities import ShippingAddress, UserAccount
from apps.accounts.domain.value_objects import AuthTokens, UserRole


class UserRepository(Protocol):
    """Persistence contract for UserAccount aggregates."""

    def exists_by_email(self, email: str) -> bool: ...

    def get_by_id(self, user_id: UUID) -> UserAccount | None: ...

    def get_display_names(self, user_ids: set[UUID]) -> dict[UUID, str]: ...

    def create_user(
        self,
        *,
        email: str,
        full_name: str,
        raw_password: str,
        role: UserRole,
        email_verified: bool = False,
    ) -> UserAccount: ...

    def authenticate(self, *, email: str, raw_password: str) -> UserAccount | None: ...

    def update_role(self, *, user_id: UUID, role: UserRole) -> UserAccount: ...


class AccountRecoveryRepository(Protocol):
    """Reads and writes needed to reset a password or confirm an email address."""

    def get_by_id(self, user_id: UUID) -> UserAccount | None: ...

    def get_by_email(self, email: str) -> UserAccount | None: ...

    def set_password(self, *, user_id: UUID, raw_password: str) -> None: ...

    def mark_email_verified(self, user_id: UUID) -> None: ...


class AccountLinkTokenPort(Protocol):
    """Signs and checks the one-purpose tokens placed in emailed links."""

    def issue_password_reset(self, user_id: UUID) -> str: ...

    def read_password_reset(self, token: str) -> UUID | None:
        """Return the account, or None if the token is invalid, expired, or already used."""
        ...

    def issue_email_verification(self, user: UserAccount) -> str: ...

    def read_email_verification(self, token: str) -> tuple[UUID, str] | None:
        """Return the account and the address the link was sent to, or None if not valid."""
        ...


class AccountMailerPort(Protocol):
    """Sends account emails. Runs in a background worker."""

    def send_password_reset(self, user: UserAccount, token: str) -> None: ...

    def send_email_verification(self, user: UserAccount, token: str) -> None: ...


class AccountMailQueuePort(Protocol):
    """Hands account emails to a background worker."""

    def queue_password_reset(self, email: str) -> None: ...

    def queue_email_verification(self, user_id: UUID) -> None: ...


class AddressRepository(Protocol):
    """Persistence contract for saved buyer shipping addresses."""

    def list_for_user(self, user_id: UUID) -> tuple[ShippingAddress, ...]: ...

    def create_address(
        self,
        *,
        user_id: UUID,
        label: str,
        recipient_name: str,
        phone: str,
        address_line: str,
        district: str,
        province: str,
        postal_code: str,
        is_default: bool,
    ) -> ShippingAddress: ...

    def update_address(
        self,
        *,
        user_id: UUID,
        address_id: UUID,
        label: str | None = None,
        recipient_name: str | None = None,
        phone: str | None = None,
        address_line: str | None = None,
        district: str | None = None,
        province: str | None = None,
        postal_code: str | None = None,
        is_default: bool | None = None,
    ) -> ShippingAddress | None: ...

    def delete_address(self, *, user_id: UUID, address_id: UUID) -> bool: ...


class PasswordPolicyPort(Protocol):
    """Rules a newly chosen password must satisfy."""

    def ensure_acceptable(self, *, raw_password: str, email: str, full_name: str) -> None:
        """Raise ValidationDomainError when the password is too weak."""
        ...


class TokenServicePort(Protocol):
    """Token issuance, rotation, and revocation contract."""

    def issue_pair(self, user: UserAccount) -> AuthTokens: ...

    def rotate_refresh(self, refresh_token: str) -> AuthTokens: ...

    def revoke_refresh(self, refresh_token: str) -> None: ...
