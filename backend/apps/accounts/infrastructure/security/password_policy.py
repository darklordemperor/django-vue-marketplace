"""Applies Django's AUTH_PASSWORD_VALIDATORS to passwords chosen through the API."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.accounts.infrastructure.persistence.models import UserModel
from shared_kernel.domain.exceptions import ValidationDomainError


class DjangoPasswordPolicy:
    """PasswordPolicyPort backed by the validators in settings."""

    def ensure_acceptable(self, *, raw_password: str, email: str, full_name: str) -> None:
        try:
            validate_password(raw_password, user=UserModel(email=email, full_name=full_name))
        except ValidationError as exc:
            raise ValidationDomainError(
                " ".join(exc.messages), details={"password": exc.messages}
            ) from exc
