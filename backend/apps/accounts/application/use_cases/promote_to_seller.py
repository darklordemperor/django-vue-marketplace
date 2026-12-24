"""Use case: Promote an approved vendor applicant to SELLER role."""

from uuid import UUID

from apps.accounts.application.dto import UserProfileResult
from apps.accounts.domain.exceptions import UserNotFoundError
from apps.accounts.domain.repositories import UserRepository
from apps.accounts.domain.value_objects import UserRole


class PromoteUserToSellerUseCase:
    """Upgrades a customer account to SELLER while preserving ADMIN accounts."""

    def __init__(self, *, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def execute(self, user_id: UUID) -> UserProfileResult:
        """Ensure user exists and promote CUSTOMER -> SELLER."""
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        user.ensure_active()
        if user.role == UserRole.CUSTOMER:
            user = self._user_repo.update_role(user_id=user_id, role=UserRole.SELLER)
        return UserProfileResult.from_entity(user)
