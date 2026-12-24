"""SimpleJWT adapter implementing TokenServicePort."""

from typing import Any, cast
from uuid import UUID

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.domain.entities import UserAccount
from apps.accounts.domain.repositories import UserRepository
from apps.accounts.domain.value_objects import AuthTokens
from shared_kernel.domain.exceptions import AuthenticationDomainError


class SimpleJwtTokenService:
    """Issues, rotates, and blacklists JWT pairs via djangorestframework-simplejwt."""

    def __init__(self, *, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def issue_pair(self, user: UserAccount) -> AuthTokens:
        """Generate signed access and refresh JWTs carrying role claims."""
        refresh = RefreshToken()
        refresh["user_id"] = str(user.id)
        refresh["email"] = user.email
        refresh["role"] = user.role.value
        access = refresh.access_token
        access["user_id"] = str(user.id)
        access["email"] = user.email
        access["role"] = user.role.value
        return AuthTokens(access_token=str(access), refresh_token=str(refresh))

    def rotate_refresh(self, refresh_token: str) -> AuthTokens:
        """Blacklist the supplied refresh token and issue a fresh pair for active users."""
        try:
            incoming = RefreshToken(cast(Any, refresh_token))
            raw_user_id = incoming.get("user_id")
            if not raw_user_id:
                raise AuthenticationDomainError("Invalid refresh token claims.")
            user = self._user_repo.get_by_id(UUID(str(raw_user_id)))
            if user is None:
                raise AuthenticationDomainError("Account no longer exists.")
            user.ensure_active()
            incoming.blacklist()
            return self.issue_pair(user)
        except TokenError as exc:
            raise AuthenticationDomainError("Refresh token is invalid or expired.") from exc

    def revoke_refresh(self, refresh_token: str) -> None:
        """Blacklist a refresh token on logout."""
        try:
            token = RefreshToken(cast(Any, refresh_token))
            token.blacklist()
        except TokenError as exc:
            raise AuthenticationDomainError("Refresh token is invalid or already revoked.") from exc
