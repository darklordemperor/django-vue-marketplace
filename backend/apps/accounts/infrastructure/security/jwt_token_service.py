"""SimpleJWT adapter implementing TokenServicePort."""

from typing import Any, cast
from uuid import UUID

from django.utils.crypto import constant_time_compare
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from apps.accounts.domain.entities import UserAccount
from apps.accounts.domain.repositories import UserRepository
from apps.accounts.domain.value_objects import AuthTokens
from apps.accounts.infrastructure.persistence.models import UserModel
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
        # Copied to the access token too; JWTAuthentication compares it on every request, so
        # changing the password signs out every device
        refresh[jwt_settings.REVOKE_TOKEN_CLAIM] = self._password_fingerprint(user.id)
        access = refresh.access_token
        access["user_id"] = str(user.id)
        access["email"] = user.email
        access["role"] = user.role.value
        return AuthTokens(access_token=str(access), refresh_token=str(refresh))

    @staticmethod
    def _password_fingerprint(user_id: UUID) -> str:
        password_hash = UserModel.objects.values_list("password", flat=True).get(id=user_id)
        return str(get_md5_hash_password(password_hash))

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
            claimed = str(incoming.get(jwt_settings.REVOKE_TOKEN_CLAIM, ""))
            if not constant_time_compare(claimed, self._password_fingerprint(user.id)):
                raise AuthenticationDomainError("Please sign in again.")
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
