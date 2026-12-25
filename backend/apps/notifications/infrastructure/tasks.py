"""Celery task and transaction.on_commit transactional outbox dispatcher."""

from datetime import timedelta
from uuid import UUID

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from shared_kernel.infrastructure.cleanup import delete_in_batches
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


@shared_task(name="notifications.send_notification_email")
def send_notification_email_task(email_id: str) -> bool:
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.send_notification_email_use_case().execute(UUID(email_id))


@shared_task(name="notifications.retry_unsent_emails")
def retry_unsent_emails_task() -> int:
    """Periodic task sending emails whose first attempt was lost or failed."""
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.retry_unsent_emails_use_case().execute()


class CeleryEmailQueue:
    """EmailQueuePort backed by Celery."""

    def queue_after_commit(self, email_id: UUID) -> None:
        # If this step is lost, retry_unsent_emails_task finds the saved email
        transaction.on_commit(
            lambda: enqueue_or_leave_for_sweeper(send_notification_email_task, str(email_id)),
            robust=True,
        )


@shared_task(name="notifications.delete_old_outbox_events")
def delete_old_outbox_events_task(keep_days: int = 30) -> int:
    """Nightly: delete delivered events. Failed ones stay for a person to look at."""
    from apps.notifications.domain.entities import OutboxStatus
    from apps.notifications.infrastructure.persistence.models import OutboxEventModel

    return delete_in_batches(
        OutboxEventModel.objects.filter(
            status=OutboxStatus.PROCESSED.value,
            processed_at__lt=timezone.now() - timedelta(days=keep_days),
        )
    )


class TransactionalOutboxDispatcher:
    """Defers outbox delivery strictly until PostgreSQL commits the enclosing transaction."""

    def dispatch_after_commit(self, event_id: UUID) -> None:
        # If this step is lost, redeliver_outbox_events_task finds the saved event
        transaction.on_commit(
            lambda: enqueue_or_leave_for_sweeper(process_outbox_event_task, str(event_id)),
            robust=True,
        )
