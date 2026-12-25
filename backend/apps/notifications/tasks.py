"""Celery autodiscover bridge for notifications tasks."""

from apps.notifications.infrastructure.tasks import (
    delete_old_outbox_events_task,
    process_outbox_event_task,
    redeliver_outbox_events_task,
    retry_unsent_emails_task,
    send_notification_email_task,
)

__all__ = [
    "delete_old_outbox_events_task",
    "process_outbox_event_task",
    "redeliver_outbox_events_task",
    "retry_unsent_emails_task",
    "send_notification_email_task",
]
