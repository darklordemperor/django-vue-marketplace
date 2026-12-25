"""Account emails sent through Django's configured email backend."""

from django.conf import settings
from django.core.mail import send_mail

from apps.accounts.domain.entities import UserAccount


def _link(path: str, token: str) -> str:
    # After the "#", so the token never reaches server logs or the Referer header
    return f"{settings.FRONTEND_BASE_URL}{path}#token={token}"


class DjangoAccountMailer:
    """AccountMailerPort sending plain-text email."""

    def send_password_reset(self, user: UserAccount, token: str) -> None:
        minutes = settings.PASSWORD_RESET_TIMEOUT // 60
        send_mail(
            subject="Reset your DVM Marketplace password",
            message=(
                f"Hi {user.full_name},\n\n"
                "Open this link to choose a new password:\n"
                f"{_link('/auth/reset-password', token)}\n\n"
                f"It works once and expires in {minutes} minutes. "
                "If you didn't ask for this, ignore this email and nothing will change.\n"
            ),
            from_email=None,
            recipient_list=[user.email],
        )

    def send_email_verification(self, user: UserAccount, token: str) -> None:
        send_mail(
            subject="Confirm your email for DVM Marketplace",
            message=(
                f"Hi {user.full_name},\n\n"
                "Open this link to confirm your email address:\n"
                f"{_link('/auth/verify-email', token)}\n\n"
                "If you didn't create this account, ignore this email.\n"
            ),
            from_email=None,
            recipient_list=[user.email],
        )
