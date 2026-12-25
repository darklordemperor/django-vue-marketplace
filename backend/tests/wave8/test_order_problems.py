"""What buyers and sellers can do when a shop is suspended or a parcel is late or lost."""

from datetime import timedelta
from typing import Any

import pytest
from django.db.models import F

from apps.orders.infrastructure.persistence.models import SellerSubOrderModel
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db

LOST = {"reason": "It never arrived"}


def _paid_order(market: Market, *steps: str) -> dict[str, Any]:
    order = market.place_order({"alpha": 1, "beta": 1})
    market.pay(order["id"])
    market.ship(order, "alpha", *steps)
    return order


def _let_days_pass(days: int) -> None:
    ago = timedelta(days=days)
    SellerSubOrderModel.objects.update(
        created_at=F("created_at") - ago,
        shipped_at=F("shipped_at") - ago,
        delivered_at=F("delivered_at") - ago,
    )


def _suspend_alpha(market: Market) -> None:
    store_id = market.sellers["alpha"].get("/api/v1/vendors/me/").json()["id"]
    res = market.admin.post(
        f"/api/v1/vendors/admin/stores/{store_id}/review/",
        {"action": "suspend", "reason": "Too many complaints"},
        format="json",
    )
    assert res.status_code == 200, res.content


def _decide(market: Market, dispute: dict[str, Any], decision: str) -> None:
    res = market.admin.post(
        f"/api/v1/orders/admin/disputes/{dispute['id']}/resolve/",
        {"decision": decision},
        format="json",
    )
    assert res.status_code == 200, res.content


def test_a_suspended_shop_can_finish_its_orders_but_not_sell_or_withdraw(
    market: Market,
) -> None:
    order = _paid_order(market)
    _suspend_alpha(market)
    seller = market.sellers["alpha"]

    market.ship(order, "alpha", "packed", "shipped", "delivered")
    assert seller.get("/api/v1/orders/seller/sub-orders/").json()["total_count"] == 1
    assert seller.get("/api/v1/orders/seller/disputes/").status_code == 200
    assert market.wallet("alpha")["held_satang"] == 95_000

    assert market.try_place_order({"beta": 1}).status_code == 201
    assert seller.get("/api/v1/catalog/seller/products/").status_code == 403
    withdrawal = {"amount_satang": 100, "bank_account_label": "Test Bank 001"}
    assert (
        seller.post("/api/v1/payouts/seller/requests/", withdrawal, format="json").status_code
        == 403
    )


def test_a_buyer_can_cancel_a_packed_order_of_a_suspended_shop(market: Market) -> None:
    order = _paid_order(market, "packed")
    assert market.buyer_action(order, "alpha", "cancel").status_code == 409

    _suspend_alpha(market)
    seen = market.sub_order(market.get_order(order["id"]), "alpha")
    assert seen["can_buyer_cancel"] is True
    cancelled = market.cancel_store(order, "alpha")
    assert market.sub_order(cancelled, "alpha")["fulfillment_status"] == "refunded"


def test_a_buyer_can_cancel_a_packed_order_that_is_not_shipped_in_time(market: Market) -> None:
    order = _paid_order(market, "packed")
    _let_days_pass(4)
    assert market.buyer_action(order, "alpha", "cancel").status_code == 409
    _let_days_pass(1)
    assert market.buyer_action(order, "alpha", "cancel").status_code == 200
    assert market.stock("alpha") == (10, 0)


def test_a_lost_parcel_is_refunded_without_touching_stock_or_earnings(market: Market) -> None:
    order = _paid_order(market, "packed", "shipped")
    _let_days_pass(13)
    assert market.buyer_action(order, "alpha", "dispute", **LOST).status_code == 409
    _let_days_pass(1)
    dispute = market.buyer_action(order, "alpha", "dispute", **LOST)
    assert dispute.status_code == 201, dispute.content

    _decide(market, dispute.json(), "approve_refund")

    refunded = [p["amount_satang"] for p in market.payments(order["id"]) if "refund" in p["status"]]
    assert refunded == [100_000]
    assert market.stock("alpha") == (9, 0)
    assert market.wallet("alpha")["entries"] == []


def test_marking_a_reported_parcel_delivered_does_not_release_the_money(market: Market) -> None:
    order = _paid_order(market, "packed", "shipped")
    _let_days_pass(14)
    dispute = market.buyer_action(order, "alpha", "dispute", **LOST).json()
    market.ship(order, "alpha", "delivered")
    _let_days_pass(30)
    assert market.wallet("alpha")["held_satang"] == 95_000
    assert market.buyer_action(order, "alpha", "confirm-receipt").status_code == 409

    _decide(market, dispute, "reject")
    assert market.wallet("alpha")["available_balance_satang"] == 95_000
    assert market.buyer_action(order, "alpha", "dispute", **LOST).status_code == 409


def test_a_parcel_that_arrives_after_the_decision_can_be_reported_again(market: Market) -> None:
    order = _paid_order(market, "packed", "shipped")
    _let_days_pass(14)
    _decide(market, market.buyer_action(order, "alpha", "dispute", **LOST).json(), "reject")
    assert market.buyer_action(order, "alpha", "dispute", **LOST).status_code == 409
    market.ship(order, "alpha", "delivered")
    again = market.buyer_action(order, "alpha", "dispute", reason="It arrived broken")
    assert again.status_code == 201, again.content
