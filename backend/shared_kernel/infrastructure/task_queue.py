"""Hands work to Celery without failing the request when the queue is unreachable."""

import logging
from typing import Any

from kombu.exceptions import OperationalError

logger = logging.getLogger(__name__)


def enqueue_or_leave_for_sweeper(task: Any, *args: str) -> None:
    """Queue `task`, or log that the queue is down.

    Only for work already saved in PostgreSQL that a periodic task picks up again.
    """
    try:
        task.delay(*args)
    except OperationalError:
        logger.warning("Queue unreachable; %s%s waits for the next sweep.", task.name, args)
