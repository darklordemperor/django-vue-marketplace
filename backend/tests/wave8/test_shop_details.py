"""Sellers edit their own shop after it is approved."""

from typing import Any

import pytest
from rest_framework.test import APIClient

from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db

DETAILS = {
    "store_name": "Alpha Audio",
    "description": "Headphones and cables",
    "shipping_fee_satang": 5_000,
    "free_shipping_from_satang": 200_000,
}


def _edit(client: APIClient, **changes: Any) -> Any:
    return client.put("/api/v1/vendors/me/", DETAILS | changes, format="json")


def _shop_page(slug: str) -> dict[str, Any]:
    body: dict[str, Any] = APIClient().get(f"/api/v1/vendors/stores/{slug}/").json()
    return body


@pytest.mark.django_db(transaction=True)
def test_buyers_see_the_new_details_at_the_same_link(market: Market) -> None:
    assert _shop_page("alpha-store")["store_name"] == "Alpha Store"  # now cached

    saved = _edit(market.sellers["alpha"])
    assert saved.status_code == 200, saved.content

    page = _shop_page("alpha-store")
    assert {field: page[field] for field in DETAILS} == DETAILS
    product = APIClient().get("/api/v1/catalog/products/?q=Alpha").json()["items"][0]
    assert product["store_name"] == "Alpha Audio"


def test_past_orders_keep_the_shop_name_they_were_placed_with(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    _edit(market.sellers["alpha"])
    assert market.get_order(order["id"])["sub_orders"][0]["store_name"] == "Alpha Store"


@pytest.mark.parametrize(
    "bad",
    [
        {"store_name": "  a  "},
        {"shipping_fee_satang": -1},
        {"shipping_fee_satang": 1_000_001},
        {"free_shipping_from_satang": 0},
    ],
)
def test_wrong_details_are_refused(market: Market, bad: dict[str, Any]) -> None:
    assert _edit(market.sellers["alpha"], **bad).status_code == 400


def test_only_an_approved_shop_can_be_edited(market: Market) -> None:
    store_id = market.sellers["alpha"].get("/api/v1/vendors/me/").json()["id"]
    market.admin.post(
        f"/api/v1/vendors/admin/stores/{store_id}/review/",
        {"action": "suspend", "reason": "Fake goods"},
        format="json",
    )
    assert _edit(market.sellers["alpha"]).status_code == 403
    assert _edit(market.buyer).status_code == 404
