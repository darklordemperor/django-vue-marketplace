"""Sellers get the money for a sale when the buyer is happy or can no longer complain."""

from datetime import timedelta
from typing import Any

import pytest
from django.db.models import F

from apps.orders.infrastructure.persistence.models import SellerSubOrderModel
from apps.payouts.infrastructure.persistence.models import EarningsHoldModel
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db


@pytest.fixture
def order(market: Market) -> dict[str, Any]:
    placed = market.place_order({"alpha": 1})
    market.pay(placed["id"])
    market.ship(placed, "alpha", "packed", "shipped")
    return placed


def _money(market: Market) -> tuple[int, int]:
    wallet = market.wallet("alpha")
    return wallet["held_satang"], wallet["available_balance_satang"]


def _let_days_pass(days: int) -> None:
    ago = timedelta(days=days)
    SellerSubOrderModel.objects.update(delivered_at=F("delivered_at") - ago)
    EarningsHoldModel.objects.update(release_at=F("release_at") - ago)


def test_money_is_held_until_the_return_period_ends(
    market: Market, order: dict[str, Any]
) -> None:
    market.ship(order, "alpha", "delivered")
    assert _money(market) == (95_000, 0)
    withdrawal = {"amount_satang": 95_000, "bank_account_label": "Test Bank 001"}
    early = market.sellers["alpha"].post(
        "/api/v1/payouts/seller/requests/", withdrawal, format="json"
    )
    assert early.status_code == 409

    _let_days_pass(7)
    assert _money(market) == (0, 95_000)
    late = market.buyer_action(order, "alpha", "dispute", reason="It arrived broken")
    assert late.status_code == 409, "the seller may already have been paid"


@pytest.mark.parametrize("already_marked_delivered", [True, False])
def test_the_buyer_can_release_the_money_early(
    market: Market, order: dict[str, Any], already_marked_delivered: bool
) -> None:
    if already_marked_delivered:
        market.ship(order, "alpha", "delivered")

    res = market.buyer_action(order, "alpha", "confirm-receipt")

    assert res.status_code == 200, res.content
    shipment = market.sub_order(res.json(), "alpha")
    assert shipment["fulfillment_status"] == "delivered"
    assert shipment["can_buyer_report_problem"] is False
    assert _money(market) == (0, 95_000)
    assert market.buyer_action(order, "alpha", "confirm-receipt").status_code == 409


def test_an_open_dispute_keeps_the_money_after_the_return_period(
    market: Market, order: dict[str, Any]
) -> None:
    market.ship(order, "alpha", "delivered")
    market.buyer_action(order, "alpha", "dispute", reason="It arrived broken")
    _let_days_pass(30)
    assert _money(market) == (95_000, 0)


def test_only_the_buyer_of_a_shipped_order_can_confirm_it(market: Market) -> None:
    placed = market.place_order({"alpha": 1})
    market.pay(placed["id"])
    assert market.buyer_action(placed, "alpha", "confirm-receipt").status_code == 409
    shipment = market.sub_order(placed, "alpha")["id"]
    other = market.sellers["beta"].post(
        f"/api/v1/orders/{placed['id']}/sub-orders/{shipment}/confirm-receipt/"
    )
    assert other.status_code in {403, 404}
