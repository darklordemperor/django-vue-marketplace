"""Celery task and transaction.on_commit transactional outbox dispatcher."""

from uuid import UUID

from celery import shared_task
from django.db import transaction

from shared_kernel.infrastructure.task_queue import enqueue_or_leave_for_sweeper


@shared_task(name="notifications.process_outbox_event")
def process_outbox_event_task(event_id: str) -> bool:
    """Process a committed OutboxEvent into an in-app Notification row."""
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.process_outbox_event_use_case().execute(UUID(event_id))


@shared_task(name="notifications.redeliver_outbox_events")
def redeliver_outbox_events_task() -> int:
    """Periodic task delivering events whose first attempt was lost or failed."""
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.redeliver_outbox_events_use_case().execute()


class TransactionalOutboxDispatcher:
    """Defers outbox delivery strictly until PostgreSQL commits the enclosing transaction."""

    def dispatch_after_commit(self, event_id: UUID) -> None:
        # If this step is lost, redeliver_outbox_events_task finds the saved event
        transaction.on_commit(
            lambda: enqueue_or_leave_for_sweeper(process_outbox_event_task, str(event_id)),
            robust=True,
        )
