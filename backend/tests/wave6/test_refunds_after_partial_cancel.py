"""Order-wide pay, cancel, expire, and refund steps must leave finished shipments alone."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import pytest

from apps.orders.container import OrdersContainer
from apps.orders.infrastructure.persistence.models import OrderModel
from tests.wave6.conftest import Market


def _statuses(order: dict[str, Any]) -> dict[str, str]:
    return {s["store_name"]: s["fulfillment_status"] for s in order["sub_orders"]}


def _refund(market: Market, order_id: str) -> Any:
    return market.buyer.post(f"/api/v1/payments/orders/{order_id}/refund/")


def _refunded_total(market: Market, order_id: str) -> int:
    return sum(
        p["amount_satang"] for p in market.payments(order_id) if p["status"] == "refunded"
    )


def _advance(market: Market, order: dict[str, Any], store: str, *statuses: str) -> None:
    sub_id = market.sub_order(order, store)["id"]
    for target in statuses:
        res = market.sellers[store].post(
            f"/api/v1/orders/seller/sub-orders/{sub_id}/fulfillment/",
            {"target_status": target, "tracking_number": "TH-W6-001"},
            format="json",
        )
        assert res.status_code == 200, res.content


def test_paying_does_not_revive_a_store_cancelled_before_payment(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 2})
    market.cancel_store(order, "beta")

    payment = market.pay(order["id"])

    assert payment["amount_satang"] == 100_000
    assert _statuses(market.get_order(order["id"])) == {
        "Alpha Store": "processing",
        "Beta Store": "cancelled",
    }


def test_refund_after_partial_cancel_restocks_and_repays_each_store_once(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 2})
    market.pay(order["id"])
    market.cancel_store(order, "beta")
    assert market.stock("beta") == (10, 0)

    res = _refund(market, order["id"])

    assert res.status_code == 200, res.content
    assert res.json()["status"] == "refunded"
    assert res.json()["amount_satang"] == 100_000
    assert market.stock("alpha") == (10, 0)
    assert market.stock("beta") == (10, 0)
    # Paid 180,000 in total, so exactly 180,000 goes back
    assert _refunded_total(market, order["id"]) == 180_000
    assert market.get_order(order["id"])["status"] == "refunded"


def test_refund_ignores_a_store_cancelled_before_payment(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 2})
    market.cancel_store(order, "beta")
    market.pay(order["id"])

    assert _refund(market, order["id"]).status_code == 200

    assert market.stock("beta") == (10, 0)
    assert _refunded_total(market, order["id"]) == 100_000
    assert _statuses(market.get_order(order["id"])) == {
        "Alpha Store": "refunded",
        "Beta Store": "cancelled",
    }


def test_full_refund_without_partial_cancel_marks_the_payment_refunded(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    paid = market.pay(order["id"])

    refunded = _refund(market, order["id"]).json()

    assert refunded["id"] == paid["id"]
    assert len(market.payments(order["id"])) == 1
    assert _refund(market, order["id"]).status_code in {404, 409}


@pytest.mark.parametrize("last_step", ["shipped", "delivered"])
def test_goods_that_left_the_seller_cannot_be_instantly_refunded(
    market: Market, last_step: str
) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    market.pay(order["id"])
    steps = ["packed", "shipped", "delivered"]
    _advance(market, order, "alpha", *steps[: steps.index(last_step) + 1])

    res = _refund(market, order["id"])

    assert res.status_code == 409
    assert market.stock("alpha") == (9, 0)
    assert _refunded_total(market, order["id"]) == 0


def test_expiry_leaves_reserved_stock_correct_after_a_partial_cancel(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 2})
    market.cancel_store(order, "beta")
    OrderModel.objects.filter(id=UUID(order["id"])).update(
        reservation_expires_at=datetime.now(UTC) - timedelta(minutes=1)
    )

    swept = OrdersContainer.expire_overdue_orders_use_case().execute()

    assert swept.expired_count == 1
    assert market.stock("alpha") == (10, 0)
    assert market.stock("beta") == (10, 0)
