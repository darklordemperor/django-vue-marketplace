"""Domain repository protocol for outbox events and user notifications."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from apps.notifications.domain.entities import (
    EmailStatus,
    Notification,
    NotificationEmail,
    OutboxEvent,
)


class NotificationRepository(Protocol):
    """Persistence contract for OutboxEvent and Notification records."""

    def create_outbox_event(
        self,
        *,
        topic: str,
        payload: dict[str, object],
    ) -> OutboxEvent: ...

    def get_outbox_for_update(self, event_id: UUID) -> OutboxEvent | None: ...

    def list_undelivered_outbox_ids(
        self, *, created_before: datetime, max_attempts: int, limit: int
    ) -> tuple[UUID, ...]: ...

    def mark_outbox_processed(self, event_id: UUID) -> None: ...

    def mark_outbox_failed(self, event_id: UUID) -> None: ...

    def create_notification(
        self,
        *,
        recipient_user_id: UUID,
        category: str,
        title: str,
        body: str,
        action_url: str,
    ) -> Notification: ...

    def create_email(self, notification_id: UUID) -> UUID: ...

    def claim_email(
        self, email_id: UUID, *, now: datetime, next_attempt_at: datetime
    ) -> NotificationEmail | None:
        """Reserve one attempt. None when it is not due, finished, or taken by another worker."""
        ...

    def save_email_result(
        self,
        email_id: UUID,
        *,
        status: EmailStatus,
        next_attempt_at: datetime | None = None,
        last_error: str = "",
    ) -> None: ...

    def list_due_email_ids(self, *, now: datetime, limit: int) -> tuple[UUID, ...]: ...

    def list_for_user(
        self,
        user_id: UUID,
        *,
        limit: int = 25,
    ) -> tuple[tuple[Notification, ...], int]: ...

    def mark_read(self, *, user_id: UUID, notification_id: UUID) -> bool: ...

    def mark_all_read(self, *, user_id: UUID) -> int: ...
