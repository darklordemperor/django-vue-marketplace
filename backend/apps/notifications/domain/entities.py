"""Pure domain entities for Transactional Outbox events and In-App Notifications."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class OutboxStatus(StrEnum):
    """Processing lifecycle for a transactional outbox event."""

    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class EmailStatus(StrEnum):
    """Lifecycle of the email that goes with a notification."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class OutboxEvent:
    """Durable event written atomically inside the producing module's DB transaction."""

    id: UUID
    topic: str
    payload: dict[str, object]
    status: OutboxStatus
    attempts: int
    created_at: datetime
    processed_at: datetime | None


@dataclass(frozen=True, slots=True)
class Notification:
    """In-app notification delivered to a buyer, seller, or admin."""

    id: UUID
    recipient_user_id: UUID
    category: str
    title: str
    body: str
    action_url: str
    is_read: bool
    created_at: datetime


@dataclass(frozen=True, slots=True)
class NotificationEmail:
    """An email being sent now: this attempt belongs to the caller alone."""

    id: UUID
    attempts: int
    notification: Notification
