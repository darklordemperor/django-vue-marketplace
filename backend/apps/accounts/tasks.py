"""Celery task autodiscovery bridge (re-exports infrastructure Celery tasks)."""

from apps.accounts.infrastructure.tasks import (
    send_password_reset_email_task,
    send_verification_email_task,
)

__all__ = ["send_password_reset_email_task", "send_verification_email_task"]
