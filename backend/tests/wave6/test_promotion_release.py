"""Coupon uses and flash-sale quota come back when the order that took them falls through."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from django.core.cache import cache

from apps.orders.container import OrdersContainer
from apps.orders.infrastructure.persistence.models import OrderModel
from tests.wave6.conftest import Market

COUPON = "SAVE10"


@pytest.fixture(autouse=True)
def _clear_quota_counters() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _create_coupon(market: Market, *, max_uses: int = 5) -> None:
    res = market.admin.post(
        "/api/v1/orders/admin/coupons/",
        {
            "code": COUPON,
            "discount_type": "percentage",
            "discount_value": 10,
            "max_uses": max_uses,
        },
        format="json",
    )
    assert res.status_code == 201, res.content


def _coupon_uses(market: Market) -> int:
    coupons = market.admin.get("/api/v1/orders/admin/coupons/").json()
    uses: int = next(c["used_count"] for c in coupons if c["code"] == COUPON)
    return uses


def _start_flash_sale(market: Market, *stores: str, quota: int = 2) -> None:
    now = datetime.now(UTC)
    res = market.admin.post(
        "/api/v1/catalog/admin/flash-sales/",
        {
            "name": "Flash",
            "starts_at": (now - timedelta(minutes=5)).isoformat(),
            "ends_at": (now + timedelta(hours=1)).isoformat(),
            "items": [
                {
                    "sku_id": market.sku_ids[store],
                    "sale_price_satang": 10_000,
                    "quota_limit": quota,
                    "per_user_limit": quota,
                }
                for store in stores
            ],
        },
        format="json",
    )
    assert res.status_code == 201, res.content


def _remaining(market: Market, store: str) -> int:
    deals = market.buyer.get("/api/v1/catalog/flash-sales/active/").json()
    left: int = next(
        d["remaining_quota"] for d in deals if d["sku_id"] == market.sku_ids[store]
    )
    return left


def _expire(order_id: str) -> None:
    OrderModel.objects.filter(id=UUID(order_id)).update(
        reservation_expires_at=datetime.now(UTC) - timedelta(minutes=1)
    )
    assert OrdersContainer.expire_overdue_orders_use_case().execute().expired_count == 1


@pytest.mark.parametrize("how", ["cancel", "expire"])
def test_unpaid_order_gives_back_coupon_and_flash_quota(market: Market, how: str) -> None:
    _create_coupon(market, max_uses=1)
    _start_flash_sale(market, "alpha")
    order = market.place_order({"alpha": 2, "beta": 1}, coupon_code=COUPON)
    assert (_coupon_uses(market), _remaining(market, "alpha")) == (1, 0)

    if how == "cancel":
        assert market.buyer.post(f"/api/v1/orders/{order['id']}/cancel/").status_code == 200
    else:
        _expire(order["id"])

    assert (_coupon_uses(market), _remaining(market, "alpha")) == (0, 2)
    # Both can be used again, so the Redis counter was given back as well as the database one
    again = market.place_order({"alpha": 2}, coupon_code=COUPON)
    assert again["total_satang"] == 18_000


def test_cancelling_stores_one_by_one_gives_each_promotion_back_once(market: Market) -> None:
    _create_coupon(market)
    _start_flash_sale(market, "alpha", "beta")
    market.place_order({"beta": 1}, coupon_code=COUPON)
    order = market.place_order({"alpha": 1, "beta": 1}, coupon_code=COUPON)

    market.cancel_store(order, "alpha")
    assert (_remaining(market, "alpha"), _remaining(market, "beta")) == (2, 0)
    assert _coupon_uses(market) == 2  # still discounting the other store

    market.cancel_store(order, "beta")
    assert (_remaining(market, "alpha"), _remaining(market, "beta")) == (2, 1)
    assert _coupon_uses(market) == 1  # the first order keeps its use


def test_refund_returns_quota_with_the_stock_but_keeps_the_coupon_spent(market: Market) -> None:
    _create_coupon(market)
    _start_flash_sale(market, "alpha", "beta")
    order = market.place_order({"alpha": 1, "beta": 1}, coupon_code=COUPON)
    market.pay(order["id"])

    market.cancel_store(order, "alpha")
    assert market.buyer.post(f"/api/v1/payments/orders/{order['id']}/refund/").status_code == 200

    assert (_remaining(market, "alpha"), _remaining(market, "beta")) == (2, 2)
    assert _coupon_uses(market) == 1


def test_failed_checkout_does_not_use_up_flash_quota(market: Market) -> None:
    _start_flash_sale(market, "alpha", quota=2)
    for _ in range(2):
        rejected = market.try_place_order({"alpha": 2}, coupon_code="NOSUCHCODE")
        assert rejected.status_code == 400

    assert market.place_order({"alpha": 2})["total_satang"] == 20_000
