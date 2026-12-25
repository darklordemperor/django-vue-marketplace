"""Notification emails sent through Django's configured email backend."""

from smtplib import SMTPException, SMTPRecipientsRefused

from django.conf import settings
from django.core.mail import send_mail

from apps.notifications.application.ports import (
    EmailRecipient,
    EmailRefusedError,
    EmailUnavailableError,
)
from apps.notifications.domain.entities import Notification


class DjangoNotificationMailer:
    """NotificationMailerPort sending plain-text email."""

    def send(self, recipient: EmailRecipient, notification: Notification) -> None:
        link = (
            f"Open it here:\n{settings.FRONTEND_BASE_URL}{notification.action_url}\n"
            if notification.action_url
            else ""
        )
        try:
            send_mail(
                # Store names are part of titles, and a subject must be a single line
                subject=" ".join(notification.title.split()),
                message=f"Hi {recipient.full_name},\n\n{notification.body}\n\n{link}",
                from_email=None,
                recipient_list=[recipient.email],
            )
        except SMTPRecipientsRefused as exc:
            raise EmailRefusedError(type(exc).__name__) from exc
        except (SMTPException, OSError) as exc:
            raise EmailUnavailableError(type(exc).__name__) from exc
