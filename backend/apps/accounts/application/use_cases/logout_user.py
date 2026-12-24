"""Use case: Revoke a refresh token on logout."""

from apps.accounts.application.dto import LogoutCommand
from apps.accounts.domain.repositories import TokenServicePort


class LogoutUserUseCase:
    """Blacklists the supplied refresh token."""

    def __init__(self, *, token_service: TokenServicePort) -> None:
        self._token_service = token_service

    def execute(self, cmd: LogoutCommand) -> None:
        """Revoke refresh token."""
        self._token_service.revoke_refresh(cmd.refresh_token)
