"""An open browser hears about a new notification right away."""

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

import pytest
from asgiref.sync import sync_to_async
from django.db import connection
from django.test import AsyncClient, Client, override_settings

from apps.notifications.infrastructure import live_updates
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db(transaction=True)

STREAM = "/api/v1/notifications/stream/"


def _authorization(client: Any) -> str:
    return str(client._credentials["HTTP_AUTHORIZATION"])


async def _next(events: AsyncIterator[bytes], seconds: float = 5) -> bytes:
    async with asyncio.timeout(seconds):
        return await anext(events)


def test_a_payment_reaches_the_open_browser_of_that_buyer_only(market: Market) -> None:
    order = market.place_order({"alpha": 1})

    async def scenario() -> None:
        async def open_stream(client: Any) -> AsyncIterator[bytes]:
            response = await AsyncClient().get(
                STREAM, headers={"Authorization": _authorization(client)}
            )
            assert response.status_code == 200
            assert response["Content-Type"] == "text/event-stream"
            events: AsyncIterator[bytes] = aiter(response.streaming_content)
            return events

        buyer, seller = await open_stream(market.buyer), await open_stream(market.sellers["beta"])
        assert await _next(buyer) == b"data: changed\n\n", "catches up first"
        assert await _next(seller) == b"data: changed\n\n"

        await sync_to_async(market.pay)(order["id"])

        assert await _next(buyer) == b"data: changed\n\n"
        with pytest.raises(TimeoutError):
            await _next(seller, 0.3)
        await buyer.aclose()  # type: ignore[attr-defined]
        await seller.aclose()  # type: ignore[attr-defined]

    asyncio.run(scenario())
    assert market.buyer.get("/api/v1/notifications/").json()["unread_count"] == 1


def test_the_stream_needs_a_valid_token() -> None:
    async def status(**headers: str) -> int:
        return int((await AsyncClient().get(STREAM, headers=headers)).status_code)

    assert asyncio.run(status()) == 401
    assert asyncio.run(status(Authorization="Bearer nonsense")) == 401


def test_the_stream_ends_when_the_token_expires(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(live_updates, "HEARTBEAT_SECONDS", 0.1)

    async def scenario() -> list[bytes]:
        stream = live_updates.live_event_stream(UUID(int=1), until=time.time() + 0.6)
        return [event async for event in stream]

    events = asyncio.run(scenario())
    assert events[0] == b"data: changed\n\n"
    assert set(events[1:]) == {b": still here\n\n"}


def test_without_redis_the_stream_ends_and_the_order_still_works(market: Market) -> None:
    live_updates._redis.cache_clear()
    try:
        with override_settings(REDIS_URL="redis://127.0.0.1:1/0"):

            async def scenario() -> list[bytes]:
                stream = live_updates.live_event_stream(UUID(int=1), until=time.time() + 10)
                return [event async for event in stream]

            assert asyncio.run(scenario()) == []
            order = market.place_order({"alpha": 1})
            assert market.pay(order["id"])["status"] == "succeeded"
    finally:
        live_updates._redis.cache_clear()
    assert market.buyer.get("/api/v1/notifications/").json()["unread_count"] == 1


def test_the_normal_web_server_never_holds_a_stream_open(market: Market) -> None:
    response = Client().get(STREAM, headers={"Authorization": _authorization(market.buyer)})
    assert response.status_code == 204
    assert connection.is_usable()
