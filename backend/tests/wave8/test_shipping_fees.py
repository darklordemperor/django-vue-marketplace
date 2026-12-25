"""One shipping fee per shop, the same in the cart, the order, refunds and payouts."""

from typing import Any

import pytest
from rest_framework.test import APIClient

from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db

FEE = 5_000


@pytest.fixture(autouse=True)
def alpha_charges_for_shipping(market: Market) -> None:
    res = market.sellers["alpha"].put(
        "/api/v1/vendors/me/",
        {
            "store_name": "Alpha Store",
            "description": "",
            "shipping_fee_satang": FEE,
            "free_shipping_from_satang": 200_000,
        },
        format="json",
    )
    assert res.status_code == 200, res.content


def _put_in_cart(market: Market, **quantities: int) -> dict[str, Any]:
    for store, quantity in quantities.items():
        res = market.buyer.put(
            "/api/v1/cart/items/",
            {"sku_id": market.sku_ids[store], "quantity": quantity},
            format="json",
        )
    body: dict[str, Any] = res.json()
    return body


def _coupon(market: Market) -> None:
    res = market.admin.post(
        "/api/v1/orders/admin/coupons/",
        {"code": "TENOFF", "discount_type": "percentage", "discount_value": 10},
        format="json",
    )
    assert res.status_code == 201, res.content


def test_cart_and_order_agree_on_the_total(market: Market) -> None:
    cart = _put_in_cart(market, alpha=1, beta=1)
    assert (cart["subtotal_satang"], cart["shipping_fee_satang"]) == (140_000, FEE)
    assert cart["total_satang"] == 145_000

    order = market.place_order({}, expected_total_satang=145_000)
    assert (order["total_satang"], order["shipping_fee_satang"]) == (145_000, FEE)
    assert market.sub_order(order, "alpha")["paid_satang"] == 105_000
    assert market.pay(order["id"])["amount_satang"] == 145_000


def test_shipping_is_free_from_the_amount_the_shop_chose(market: Market) -> None:
    assert _put_in_cart(market, alpha=2)["shipping_fee_satang"] == 0
    assert market.place_order({})["total_satang"] == 200_000


def test_a_coupon_takes_nothing_off_the_shipping_fee(market: Market) -> None:
    _coupon(market)
    _put_in_cart(market, alpha=1)
    preview = market.buyer.post(
        "/api/v1/orders/coupons/preview/", {"coupon_code": "TENOFF"}, format="json"
    ).json()
    assert (preview["discount_satang"], preview["final_total_satang"]) == (10_000, 95_000)
    order = market.place_order({}, coupon_code="TENOFF", expected_total_satang=95_000)
    assert order["total_satang"] == 95_000


def test_a_fee_changed_during_checkout_is_not_charged_silently(market: Market) -> None:
    res = market.try_place_order({"alpha": 1}, expected_total_satang=100_000)
    assert res.status_code == 409
    assert res.json()["error"]["details"]["total_satang"] == 105_000


def test_cancelling_one_shop_before_paying_takes_its_fee_off(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    left = market.cancel_store(order, "alpha")
    assert (left["total_satang"], left["shipping_fee_satang"]) == (40_000, 0)


def test_cancelling_after_paying_refunds_the_fee_too(market: Market) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    market.pay(order["id"])
    market.cancel_store(order, "alpha")
    refunds = [p["amount_satang"] for p in market.payments(order["id"]) if "refund" in p["status"]]
    assert refunds == [105_000]


def test_the_seller_gets_the_whole_fee_and_gives_it_back_on_a_refund(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    market.pay(order["id"])
    market.ship(order, "alpha", "packed", "shipped", "delivered")
    wallet = market.wallet("alpha")
    assert wallet["platform_fees_satang"] == 5_000, "5% of the products only"
    assert wallet["held_satang"] == 100_000

    dispute = market.buyer_action(order, "alpha", "dispute", reason="It arrived broken").json()
    resolved = market.admin.post(
        f"/api/v1/orders/admin/disputes/{dispute['id']}/resolve/",
        {"decision": "approve_refund"},
        format="json",
    ).json()
    assert resolved["refund_amount_satang"] == 105_000
    wallet = market.wallet("alpha")
    assert (wallet["held_satang"], wallet["available_balance_satang"]) == (0, 0)


def test_guest_carts_show_the_fee(market: Market) -> None:
    preview = APIClient().post(
        "/api/v1/cart/preview/",
        {"lines": [{"sku_id": market.sku_ids["alpha"], "quantity": 1}]},
        format="json",
    )
    assert preview.json()["total_satang"] == 105_000
