"""A stuck transaction gives the others a clear answer instead of an endless wait."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from typing import Any

import pytest
from django.db import connection, transaction

from apps.inventory.infrastructure.persistence.models import StockItemModel
from tests.wave6.conftest import Market
from tests.wave6.test_concurrency import _add_to_cart, _checkout, _tab


@pytest.mark.django_db
def test_the_database_enforces_time_limits() -> None:
    limits = {}
    with connection.cursor() as cursor:
        for name in ("lock_timeout", "statement_timeout", "idle_in_transaction_session_timeout"):
            cursor.execute(f"SHOW {name}")
            limits[name] = cursor.fetchone()[0]
    assert limits == {
        "lock_timeout": "5s",
        "statement_timeout": "30s",
        "idle_in_transaction_session_timeout": "1min",
    }


@pytest.mark.django_db(transaction=True)
def test_checkout_answers_busy_while_the_stock_is_stuck(market: Market) -> None:
    _add_to_cart(market.buyer, market.sku_ids["alpha"])
    locked, answered = Event(), Event()

    def hold_the_stock() -> None:
        try:
            with transaction.atomic():
                list(StockItemModel.objects.select_for_update())
                locked.set()
                answered.wait(20)
        finally:
            connection.close()

    def checkout() -> Any:
        try:
            locked.wait(10)
            with connection.cursor() as cursor:
                cursor.execute("SET lock_timeout = '200ms'")
            return _checkout(_tab(market.buyer), key="busy-order")
        finally:
            answered.set()
            connection.close()

    with ThreadPoolExecutor(2) as pool:
        holder, buyer = pool.submit(hold_the_stock), pool.submit(checkout)
        busy = buyer.result(20)
        holder.result(20)

    assert busy.status_code == 503, busy.content
    assert busy.json()["error"]["code"] == "busy_try_again"
    assert busy["Retry-After"] == "2"
    # Nothing was half-saved: the same request works once the lock is gone
    assert _checkout(market.buyer, key="busy-order").status_code == 201
    assert market.stock("alpha") == (9, 1)


def test_the_development_server_keeps_no_connections_open() -> None:
    """It starts a thread per request, so a kept connection is never used again."""
    from config.settings import local

    assert local.DATABASES["default"]["CONN_MAX_AGE"] == 0
