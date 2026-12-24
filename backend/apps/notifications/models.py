"""Django ORM discovery bridge for notifications."""

from apps.notifications.infrastructure.persistence.models import (
    NotificationModel,
    OutboxEventModel,
)

__all__ = ["NotificationModel", "OutboxEventModel"]
