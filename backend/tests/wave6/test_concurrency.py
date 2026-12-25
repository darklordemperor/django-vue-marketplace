"""Many buyers at once: every request runs in its own thread and database connection."""

from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier, BrokenBarrierError, Event
from typing import Any
from uuid import uuid4

import pytest
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository
from apps.orders.infrastructure.persistence.models import OrderModel
from apps.orders.tasks import expire_overdue_orders_task
from tests.wave6.conftest import PASSWORD, Market, login
from tests.wave6.test_promotion_release import (
    COUPON,
    _coupon_uses,
    _create_coupon,
    _start_flash_sale,
)

pytestmark = pytest.mark.django_db(transaction=True)

# A request held back by a lock never reaches the meeting point, so the other stops waiting
MEETING_TIMEOUT_SECONDS = 1.0

Call = Callable[[], Any]


@pytest.fixture(autouse=True)
def _clear_quota_counters() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _pause_before(sql_parts: tuple[str, ...], pause: Call, call: Call) -> Call:
    """Run `call`, pausing once just before the first SQL statement with all `sql_parts`."""

    def run() -> Any:
        paused = False

        def wrapper(execute: Any, sql: str, params: Any, many: bool, context: Any) -> Any:
            nonlocal paused
            if not paused and all(part in sql for part in sql_parts):
                paused = True
                pause()
            return execute(sql, params, many, context)

        with connection.execute_wrapper(wrapper):
            return call()

    return run


def _together(*calls: Call, meet_before: tuple[str, ...] | None = None) -> list[Any]:
    """Run every call at the same time. With `meet_before` they all stop at that statement
    until the last one arrives, so a race happens every time and not by luck."""
    start = Barrier(len(calls))
    meeting = Barrier(len(calls))

    def meet() -> None:
        try:
            meeting.wait(MEETING_TIMEOUT_SECONDS)
        except BrokenBarrierError:
            return

    def run(call: Call) -> Any:
        try:
            start.wait(10)
            return _pause_before(meet_before, meet, call)() if meet_before else call()
        finally:
            connection.close()

    with ThreadPoolExecutor(len(calls)) as pool:
        return [future.result(30) for future in [pool.submit(run, call) for call in calls]]


def _tab(client: APIClient) -> APIClient:
    """Another browser tab of the same person. A crash is answered with 500, not raised."""
    tab = APIClient(raise_request_exception=False)
    tab.credentials(**client._credentials)
    return tab


def _add_to_cart(client: APIClient, sku_id: str, quantity: int = 1) -> Any:
    return client.put(
        "/api/v1/cart/items/", {"sku_id": sku_id, "quantity": quantity}, format="json"
    )


def _checkout(client: APIClient, key: str = "", **extra: Any) -> Any:
    return client.post(
        "/api/v1/orders/checkout/",
        {
            "recipient_name": "Somchai Buyer",
            "phone": "0891112233",
            "address_line": "123 Rama IX Road",
            "province": "Bangkok",
            "postal_code": "10310",
            "idempotency_key": key or f"chk-{uuid4().hex}",
            **extra,
        },
        format="json",
    )


def _crowd(market: Market, size: int, *stores: str) -> list[APIClient]:
    """`size` new buyers, each with one unit of every given store's product in the cart."""
    repo = DjangoUserRepository()
    crowd = []
    for number in range(size):
        email = f"crowd{number}@w6.local"
        repo.create_user(
            email=email, full_name="Crowd Buyer", raw_password=PASSWORD, role=UserRole.CUSTOMER
        )
        client = _tab(login(email))
        # Every second buyer fills the cart the other way round
        for store in stores if number % 2 else reversed(stores):
            assert _add_to_cart(client, market.sku_ids[store]).status_code == 200
        crowd.append(client)
    return crowd


def _statuses(responses: list[Any]) -> Counter[int]:
    return Counter(res.status_code for res in responses)


# --- Crowds -----------------------------------------------------------------------------


def test_a_crowd_never_buys_more_than_the_stock(market: Market) -> None:
    crowd = _crowd(market, 14, "alpha")

    results = _together(*[lambda c=client: _checkout(c) for client in crowd])

    assert _statuses(results) == {201: 10, 409: 4}
    assert market.stock("alpha") == (0, 10)


def test_a_crowd_never_exceeds_the_flash_sale_quota_or_coupon_limit(market: Market) -> None:
    _start_flash_sale(market, "alpha", quota=3)
    _create_coupon(market, max_uses=4)
    flash_crowd = _crowd(market, 8, "alpha")

    flash = _together(*[lambda c=client: _checkout(c) for client in flash_crowd])
    assert _statuses(flash) == {201: 3, 409: 5}
    # A deal that has sold out is no longer listed
    deals = market.buyer.get("/api/v1/catalog/flash-sales/active/").json()
    assert all(deal["remaining_quota"] == 0 for deal in deals)

    for client in flash_crowd:
        client.delete("/api/v1/cart/")
        assert _add_to_cart(client, market.sku_ids["beta"]).status_code == 200
    coupon = _together(*[lambda c=c: _checkout(c, coupon_code=COUPON) for c in flash_crowd])
    assert _statuses(coupon)[201] == 4
    assert _statuses(coupon)[500] == 0
    assert _coupon_uses(market) == 4
    assert market.stock("beta") == (6, 4)


def test_carts_filled_in_opposite_order_do_not_block_each_other(market: Market) -> None:
    crowd = _crowd(market, 8, "alpha", "beta")

    results = _together(*[lambda c=client: _checkout(c) for client in crowd])

    assert _statuses(results) == {201: 8}
    assert (market.stock("alpha"), market.stock("beta")) == ((2, 8), (2, 8))


# --- One buyer, two requests ------------------------------------------------------------

RESERVING_STOCK = ("stock_items", "FOR UPDATE")


def test_a_double_click_on_place_order_gives_the_same_order_twice(market: Market) -> None:
    _add_to_cart(market.buyer, market.sku_ids["alpha"])
    tabs = _tab(market.buyer), _tab(market.buyer)

    first, second = _together(
        *[lambda t=tab: _checkout(t, key="double-click") for tab in tabs],
        meet_before=RESERVING_STOCK,
    )

    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["id"] == second.json()["id"]
    assert market.stock("alpha") == (9, 1)


def test_one_cart_in_two_tabs_becomes_one_order(market: Market) -> None:
    _add_to_cart(market.buyer, market.sku_ids["alpha"])
    tabs = _tab(market.buyer), _tab(market.buyer)

    results = _together(
        *[lambda t=tab: _checkout(t) for tab in tabs], meet_before=RESERVING_STOCK
    )

    assert _statuses(results) == {201: 1, 400: 1}
    assert market.stock("alpha") == (9, 1)


def test_an_item_added_during_checkout_stays_in_the_cart(market: Market) -> None:
    _add_to_cart(market.buyer, market.sku_ids["alpha"])
    reserving, added = Event(), Event()
    tabs = _tab(market.buyer), _tab(market.buyer)

    def pause() -> None:
        reserving.set()
        added.wait(MEETING_TIMEOUT_SECONDS)

    def add_beta() -> Any:
        reserving.wait(10)
        res = _add_to_cart(tabs[1], market.sku_ids["beta"])
        added.set()
        return res

    order, add = _together(
        _pause_before(RESERVING_STOCK, pause, lambda: _checkout(tabs[0])), add_beta
    )

    assert (order.status_code, add.status_code) == (201, 200)
    items = [
        item["sku_id"]
        for group in market.buyer.get("/api/v1/cart/").json()["vendor_groups"]
        for item in group["items"]
    ]
    assert items == [market.sku_ids["beta"]]


def test_two_first_addresses_leave_exactly_one_default(market: Market) -> None:
    def add(client: APIClient, label: str) -> Any:
        return client.post(
            "/api/v1/auth/addresses/",
            {
                "label": label,
                "recipient_name": "Somchai Buyer",
                "phone": "0891112233",
                "address_line": "123 Rama IX Road",
                "district": "Huai Khwang",
                "province": "Bangkok",
                "postal_code": "10310",
            },
            format="json",
        )

    results = _together(
        lambda: add(_tab(market.buyer), "Home"),
        lambda: add(_tab(market.buyer), "Office"),
        meet_before=('INSERT INTO "shipping_addresses"',),
    )

    assert _statuses(results) == {201: 2}
    saved = market.buyer.get("/api/v1/auth/addresses/").json()
    assert sorted(address["is_default"] for address in saved) == [False, True]


# --- Two people, one record -------------------------------------------------------------


def test_paying_while_the_order_expires_has_one_winner(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    OrderModel.objects.filter(id=order["id"]).update(
        reservation_expires_at=timezone.now() - timedelta(minutes=1)
    )
    tab = _tab(market.buyer)

    paid, expired = _together(
        lambda: tab.post(
            "/api/v1/payments/checkout/",
            {"order_id": order["id"], "idempotency_key": "pay-or-expire"},
            format="json",
        ),
        expire_overdue_orders_task,
        meet_before=('FROM "orders"', "FOR UPDATE"),
    )

    if paid.status_code == 200:
        assert (expired["expired_count"], market.get_order(order["id"])["status"]) == (0, "paid")
        assert market.stock("alpha") == (9, 0)
    else:
        assert (paid.status_code, expired["expired_count"]) == (409, 1)
        assert market.get_order(order["id"])["status"] == "cancelled"
        assert market.stock("alpha") == (10, 0)


def test_two_sellers_creating_the_same_sku_code_get_a_clear_answer(market: Market) -> None:
    category_id = market.buyer.get("/api/v1/catalog/categories/").json()[0]["id"]

    def create(store: str) -> Any:
        return _tab(market.sellers[store]).post(
            "/api/v1/catalog/seller/products/",
            {
                "category_id": category_id,
                "name": f"New {store} thing",
                "publish_immediately": True,
                "skus": [
                    {
                        "sku_code": "SAME-CODE",
                        "price_satang": 1_000,
                        "initial_stock": 1,
                        "attributes": {"size": "M"},
                    }
                ],
            },
            format="json",
        )

    results = _together(
        lambda: create("alpha"),
        lambda: create("beta"),
        meet_before=('INSERT INTO "products"',),
    )

    assert _statuses(results) == {201: 1, 409: 1}


def _earn_95_000_satang(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    market.pay(order["id"])
    shipment = market.sub_order(order, "alpha")["id"]
    for step in ("packed", "shipped", "delivered"):
        res = market.sellers["alpha"].post(
            f"/api/v1/orders/seller/sub-orders/{shipment}/fulfillment/",
            {"target_status": step, "tracking_number": "TH-1"},
            format="json",
        )
        assert res.status_code == 200, res.content


def _withdraw(client: APIClient, amount_satang: int) -> Any:
    return client.post(
        "/api/v1/payouts/seller/requests/",
        {"amount_satang": amount_satang, "bank_account_label": "Test Bank 001"},
        format="json",
    )


READING_BALANCE = ("SUM", '"payout_requests"')


def test_two_withdrawals_at_once_cannot_exceed_the_balance(market: Market) -> None:
    _earn_95_000_satang(market)
    tabs = _tab(market.sellers["alpha"]), _tab(market.sellers["alpha"])

    results = _together(
        *[lambda t=tab: _withdraw(t, 60_000) for tab in tabs], meet_before=READING_BALANCE
    )

    assert _statuses(results) == {201: 1, 409: 1}


def test_a_withdrawal_during_an_approval_sees_the_right_balance(market: Market) -> None:
    _earn_95_000_satang(market)
    pending = _withdraw(market.sellers["alpha"], 60_000)
    assert pending.status_code == 201, pending.content
    reading_balance, approved = Event(), Event()
    admin, seller = _tab(market.admin), _tab(market.sellers["alpha"])

    def pause() -> None:
        reading_balance.set()
        approved.wait(MEETING_TIMEOUT_SECONDS)

    def approve() -> Any:
        reading_balance.wait(10)
        res = admin.post(
            f"/api/v1/payouts/admin/requests/{pending.json()['id']}/review/",
            {"action": "approve"},
            format="json",
        )
        approved.set()
        return res

    second, review = _together(
        _pause_before(READING_BALANCE, pause, lambda: _withdraw(seller, 50_000)), approve
    )

    assert review.status_code == 200, review.content
    assert second.status_code == 409, "35,000 satang are left"
