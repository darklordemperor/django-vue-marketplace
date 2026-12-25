"""Sellers are told when a product is running out."""

import pytest
from rest_framework.test import APIClient

from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db(transaction=True)


def _alerts(seller: APIClient) -> list[str]:
    body = seller.get("/api/v1/notifications/").json()
    return [n["title"] for n in reversed(body["items"]) if n["category"] == "inventory"]


def test_the_owner_hears_once_when_stock_gets_low_and_once_when_it_runs_out(
    market: Market,
) -> None:
    # Alpha starts with 10 units
    sold_and_alerts = [
        (6, []),  # 4 left
        (1, ["Low stock: Alpha Product"]),  # 3 left
        (1, ["Low stock: Alpha Product"]),  # 2 left, already told
        (2, ["Low stock: Alpha Product", "Sold out: Alpha Product"]),
    ]
    for quantity, expected in sold_and_alerts:
        market.place_order({"alpha": quantity})
        assert _alerts(market.sellers["alpha"]) == expected

    assert _alerts(market.sellers["beta"]) == []


def test_a_refused_order_sends_no_alert(market: Market) -> None:
    refused = market.try_place_order({"alpha": 10}, expected_total_satang=1)
    assert refused.status_code == 409, refused.content
    assert _alerts(market.sellers["alpha"]) == []
