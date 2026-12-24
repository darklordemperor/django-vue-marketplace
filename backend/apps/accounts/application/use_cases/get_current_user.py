"""Query use case: Fetch the current authenticated user's profile."""

from uuid import UUID

from apps.accounts.application.dto import UserProfileResult
from apps.accounts.domain.exceptions import UserNotFoundError
from apps.accounts.domain.repositories import UserRepository


class GetCurrentUserQuery:
    """Loads current user entity by UUID and maps to UserProfileResult."""

    def __init__(self, *, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def execute(self, user_id: UUID) -> UserProfileResult:
        """Retrieve active user profile."""
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        user.ensure_active()
        return UserProfileResult.from_entity(user)
