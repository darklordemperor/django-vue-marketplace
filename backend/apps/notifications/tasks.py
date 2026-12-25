"""Celery autodiscover bridge for notifications tasks."""

from apps.notifications.infrastructure.tasks import (
    process_outbox_event_task,
    redeliver_outbox_events_task,
)

__all__ = ["process_outbox_event_task", "redeliver_outbox_events_task"]
