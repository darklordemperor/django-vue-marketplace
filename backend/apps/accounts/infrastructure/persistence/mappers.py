"""ORM <-> Domain Entity mapper for UserAccount."""

from apps.accounts.domain.entities import UserAccount
from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.models import UserModel


class UserMapper:
    """Translates UserModel ORM records into storage-neutral UserAccount entities."""

    @staticmethod
    def to_domain(record: UserModel) -> UserAccount:
        """Convert ORM UserModel row to immutable UserAccount entity."""
        return UserAccount(
            id=record.id,
            email=record.email,
            full_name=record.full_name,
            role=UserRole(record.role),
            is_active=record.is_active,
            created_at=record.created_at,
            is_email_verified=record.email_verified_at is not None,
        )
