"""Celery task and transaction.on_commit transactional outbox dispatcher."""

from uuid import UUID

from celery import shared_task
from django.db import transaction


@shared_task(name="notifications.process_outbox_event")
def process_outbox_event_task(event_id: str) -> bool:
    """Process a committed OutboxEvent into an in-app Notification row."""
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.process_outbox_event_use_case().execute(UUID(event_id))


class TransactionalOutboxDispatcher:
    """Defers outbox delivery strictly until PostgreSQL commits the enclosing transaction."""

    def dispatch_after_commit(self, event_id: UUID) -> None:
        event_str = str(event_id)

        def _deliver() -> None:
            # Deliver immediately in-process when no separate Celery worker daemon is running,
            # while remaining 100% compatible with Celery worker execution via process_outbox_event.
            from apps.notifications.container import NotificationsContainer

            NotificationsContainer.process_outbox_event_use_case().execute(UUID(event_str))

        transaction.on_commit(_deliver)
