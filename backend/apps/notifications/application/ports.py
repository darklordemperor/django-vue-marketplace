"""Outbound ports: async work after the commit, and email."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from apps.notifications.domain.entities import Notification


class OutboxDispatcherPort(Protocol):
    """Schedules an outbox event for async Celery execution strictly after commit."""

    def dispatch_after_commit(self, event_id: UUID) -> None: ...


class LiveUpdatesPort(Protocol):
    """Tells the user's open browsers to look for news, once the transaction has committed."""

    def announce_after_commit(self, user_id: UUID) -> None: ...


class EmailQueuePort(Protocol):
    """Starts sending a saved email once the current transaction has committed."""

    def queue_after_commit(self, email_id: UUID) -> None: ...


@dataclass(frozen=True, slots=True)
class EmailRecipient:
    email: str
    full_name: str


class RecipientPort(Protocol):
    """Looks up where a user gets their email. None when the account is gone."""

    def get_recipient(self, user_id: UUID) -> EmailRecipient | None: ...


class EmailUnavailableError(Exception):
    """The mail server could not be reached or was not ready. Trying later can work."""


class EmailRefusedError(Exception):
    """The mail server says this address does not exist. Trying again will not help."""


class NotificationMailerPort(Protocol):
    """Sends one email, or raises EmailUnavailableError or EmailRefusedError."""

    def send(self, recipient: EmailRecipient, notification: Notification) -> None: ...
