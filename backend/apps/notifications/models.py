"""Django ORM discovery bridge for notifications."""

from apps.notifications.infrastructure.persistence.models import (
    NotificationEmailModel,
    NotificationModel,
    OutboxEventModel,
)

__all__ = ["NotificationEmailModel", "NotificationModel", "OutboxEventModel"]
