"""Outbound port for scheduling async outbox processing after DB commit."""

from typing import Protocol
from uuid import UUID


class OutboxDispatcherPort(Protocol):
    """Schedules an outbox event for async Celery execution strictly after commit."""

    def dispatch_after_commit(self, event_id: UUID) -> None: ...
