"""Use case: Rotate refresh token and issue a fresh token pair."""

from apps.accounts.application.dto import RefreshTokenCommand
from apps.accounts.domain.repositories import TokenServicePort
from apps.accounts.domain.value_objects import AuthTokens


class RefreshSessionUseCase:
    """Rotates an active refresh token."""

    def __init__(self, *, token_service: TokenServicePort) -> None:
        self._token_service = token_service

    def execute(self, cmd: RefreshTokenCommand) -> AuthTokens:
        """Exchange a valid refresh token for a rotated pair."""
        return self._token_service.rotate_refresh(cmd.refresh_token)
