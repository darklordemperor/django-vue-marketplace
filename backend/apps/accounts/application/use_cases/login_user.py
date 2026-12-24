"""Use case: Authenticate an existing user with email and password."""

from apps.accounts.application.dto import (
    AuthenticatedSessionResult,
    LoginCommand,
    UserProfileResult,
)
from apps.accounts.domain.exceptions import InvalidCredentialsError
from apps.accounts.domain.repositories import TokenServicePort, UserRepository
from apps.accounts.domain.value_objects import EmailAddress


class LoginUserUseCase:
    """Authenticates a user, verifies active status, and issues JWT pair."""

    def __init__(
        self,
        *,
        user_repo: UserRepository,
        token_service: TokenServicePort,
    ) -> None:
        self._user_repo = user_repo
        self._token_service = token_service

    def execute(self, cmd: LoginCommand) -> AuthenticatedSessionResult:
        """Verify credentials and return session payload."""
        email = EmailAddress(cmd.email)
        user = self._user_repo.authenticate(email=email.value, raw_password=cmd.password)
        if user is None:
            raise InvalidCredentialsError()

        user.ensure_active()
        tokens = self._token_service.issue_pair(user)
        return AuthenticatedSessionResult(
            user=UserProfileResult.from_entity(user),
            tokens=tokens,
        )
