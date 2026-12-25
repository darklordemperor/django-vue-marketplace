"""Signed tokens for links in account emails."""

from uuid import UUID

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing

from apps.accounts.domain.entities import UserAccount
from apps.accounts.infrastructure.persistence.models import UserModel

_VERIFY_SALT = "accounts.email-verification"
_UUID_HEX_LENGTH = 32


class DjangoAccountLinkTokens:
    """AccountLinkTokenPort built on Django's token generator and signing."""

    def issue_password_reset(self, user_id: UUID) -> str:
        user = UserModel.objects.get(id=user_id)
        return f"{user_id.hex}{default_token_generator.make_token(user)}"

    def read_password_reset(self, token: str) -> UUID | None:
        try:
            user_id = UUID(hex=token[:_UUID_HEX_LENGTH])
        except ValueError:
            return None
        # Locked so two requests cannot both use the token before the password changes
        user = UserModel.objects.select_for_update().filter(id=user_id).first()
        if user is None or not default_token_generator.check_token(
            user, token[_UUID_HEX_LENGTH:]
        ):
            return None
        return user_id

    def issue_email_verification(self, user: UserAccount) -> str:
        return str(signing.dumps([user.id.hex, user.email], salt=_VERIFY_SALT))

    def read_email_verification(self, token: str) -> tuple[UUID, str] | None:
        try:
            user_id, email = signing.loads(
                token, salt=_VERIFY_SALT, max_age=settings.EMAIL_VERIFICATION_TIMEOUT
            )
        except signing.BadSignature:
            return None
        return UUID(hex=user_id), str(email)
