"""Tells open browsers that a user has something new, through Redis.

Only the news that there is news travels here. The browser then loads the notifications as
usual, so a lost message is never a lost notification.
"""

import asyncio
import contextlib
import logging
import time
from collections import defaultdict
from collections.abc import AsyncIterator, Iterable
from functools import cache
from uuid import UUID

from django.conf import settings
from django.db import transaction
from redis import Redis
from redis.asyncio import Redis as AsyncRedis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

CHANNEL_PREFIX = "notifications:"
HEARTBEAT_SECONDS = 15.0


@cache
def _redis() -> Redis:
    return Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1)


class RedisLiveUpdates:
    """LiveUpdatesPort: any process can announce, such as the Celery worker."""

    def announce_after_commit(self, user_id: UUID) -> None:
        transaction.on_commit(
            lambda: _redis().publish(f"{CHANNEL_PREFIX}{user_id}", "changed"), robust=True
        )


class LiveUpdateHub:
    """Shares one Redis connection between all browsers that this process serves."""

    def __init__(self) -> None:
        self._listeners: dict[str, set[asyncio.Event]] = defaultdict(set)
        self._reader: asyncio.Task[None] | None = None
        self.is_connected = False

    @contextlib.asynccontextmanager
    async def listen(self, user_id: UUID) -> AsyncIterator[asyncio.Event]:
        news = asyncio.Event()
        self._listeners[str(user_id)].add(news)
        if self.is_connected:
            news.set()
        elif self._reader is None:
            self._reader = asyncio.create_task(self._read())
        try:
            yield news
        finally:
            self._listeners[str(user_id)].discard(news)
            if not self._listeners[str(user_id)]:
                del self._listeners[str(user_id)]
            if not self._listeners and self._reader is not None:
                self._reader.cancel()

    async def _read(self) -> None:
        try:
            async with (
                AsyncRedis.from_url(
                    settings.REDIS_URL, socket_connect_timeout=2, socket_keepalive=True
                ) as redis,
                redis.pubsub() as pubsub,
            ):
                await pubsub.psubscribe(f"{CHANNEL_PREFIX}*")
                async for message in pubsub.listen():
                    if message["type"] == "psubscribe":
                        self.is_connected = True
                        self._wake(self._listeners)
                    elif message["type"] == "pmessage":
                        user_id = message["channel"].decode().removeprefix(CHANNEL_PREFIX)
                        if user_id in self._listeners:
                            self._wake([user_id])
        except (RedisError, OSError):
            logger.warning("Live updates lost their Redis connection", exc_info=True)
        finally:
            self.is_connected = False
            self._reader = None
            # They see that the connection is gone and end their streams
            self._wake(self._listeners)

    def _wake(self, user_ids: Iterable[str]) -> None:
        for user_id in user_ids:
            for news in self._listeners[user_id]:
                news.set()


hub = LiveUpdateHub()


async def live_event_stream(user_id: UUID, *, until: float) -> AsyncIterator[bytes]:
    """Server-sent events until the access token expires or Redis is gone.

    The first event comes right after subscribing, so the browser also catches up on
    whatever happened while it was not connected.
    """
    async with hub.listen(user_id) as news:
        while (seconds_left := until - time.time()) > 0:
            try:
                async with asyncio.timeout(min(HEARTBEAT_SECONDS, seconds_left)):
                    await news.wait()
            except TimeoutError:
                if not hub.is_connected:
                    return
                yield b": still here\n\n"  # finds out about browsers that are gone
                continue
            if not hub.is_connected:
                return
            news.clear()
            yield b"data: changed\n\n"
