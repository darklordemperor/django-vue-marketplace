"""Celery tasks sending account emails, and the queue adapter that starts them."""

from smtplib import SMTPException
from uuid import UUID

from celery import shared_task

_RETRY = {
    "autoretry_for": (SMTPException, OSError),
    "retry_backoff": 30,
    "retry_backoff_max": 900,
    "max_retries": 5,
}


@shared_task(name="accounts.send_password_reset_email", **_RETRY)
def send_password_reset_email_task(email: str) -> None:
    from apps.accounts.container import AccountsContainer

    AccountsContainer.send_account_email_use_case().password_reset(email)


@shared_task(name="accounts.send_verification_email", **_RETRY)
def send_verification_email_task(user_id: str) -> None:
    from apps.accounts.container import AccountsContainer

    AccountsContainer.send_account_email_use_case().email_verification(UUID(user_id))


class CeleryAccountMailQueue:
    """AccountMailQueuePort backed by Celery."""

    def queue_password_reset(self, email: str) -> None:
        send_password_reset_email_task.delay(email)

    def queue_email_verification(self, user_id: UUID) -> None:
        send_verification_email_task.delay(str(user_id))
