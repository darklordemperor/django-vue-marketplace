"""Sellers can edit a product, and nobody's work or price is changed behind their back."""

from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from django.utils import timezone

from apps.catalog.infrastructure.persistence.models import ProductSkuModel
from tests.wave6.conftest import Market
from tests.wave6.test_concurrency import _add_to_cart, _checkout, _tab, _together

pytestmark = pytest.mark.django_db


def _product(market: Market, store: str = "alpha") -> dict[str, Any]:
    products = market.sellers[store].get("/api/v1/catalog/seller/products/").json()
    product: dict[str, Any] = products[0]
    return product


def _edit(market: Market, product: dict[str, Any], store: str = "alpha", **changes: Any) -> Any:
    return market.sellers[store].patch(
        f"/api/v1/catalog/seller/products/{product['id']}/",
        {"version": product["version"], **changes},
        format="json",
    )


def _price(product: dict[str, Any], price_satang: int) -> list[dict[str, Any]]:
    return [{"id": product["skus"][0]["id"], "price_satang": price_satang}]


def test_an_edit_reaches_the_shop_the_filters_and_the_stock_list(market: Market) -> None:
    product = _product(market)
    category = market.admin.post(
        "/api/v1/catalog/admin/categories/", {"name": "Audio"}, format="json"
    ).json()

    res = _edit(
        market,
        product,
        name="  Better Name  ",
        description="New text",
        category_id=category["id"],
        skus=_price(product, 250_000),
    )

    assert res.status_code == 200, res.content
    assert res.json()["version"] == product["version"] + 1
    shown = market.buyer.get(f"/api/v1/catalog/products/{product['slug']}/").json()
    assert (shown["name"], shown["description"]) == ("Better Name", "New text")
    assert (shown["category_name"], shown["min_price_satang"]) == ("Audio", 250_000)
    assert shown["skus"][0]["price_satang"] == 250_000
    stock = market.sellers["alpha"].get("/api/v1/inventory/seller/items/").json()[0]
    assert (stock["product_name"], stock["available_qty"]) == ("Better Name", 10)


def test_fields_that_are_not_sent_stay_the_same(market: Market) -> None:
    product = _product(market)
    edited = _edit(market, product, description="Only this").json()
    assert edited["description"] == "Only this"
    for field in ("name", "category_id", "min_price_satang", "skus"):
        assert edited[field] == product[field]


def test_an_edit_based_on_an_old_page_is_refused(market: Market) -> None:
    opened_in_two_tabs = _product(market)
    assert _edit(market, opened_in_two_tabs, name="First tab").status_code == 200

    second = _edit(market, opened_in_two_tabs, description="Second tab")

    assert second.status_code == 409
    assert second.json()["error"]["code"] == "product_changed"
    product = _product(market)
    assert (product["name"], product["description"]) == ("First tab", "")
    assert _edit(market, product, description="Second tab").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_only_one_of_two_edits_at_the_same_moment_wins(market: Market) -> None:
    product = _product(market)
    url = f"/api/v1/catalog/seller/products/{product['id']}/"

    def save(name: str) -> Any:
        tab = _tab(market.sellers["alpha"])
        return lambda: tab.patch(url, {"version": 1, "name": name}, format="json")

    results = _together(save("Name one"), save("Name two"), meet_before=("UPDATE", '"products"'))
    assert sorted(r.status_code for r in results) == [200, 409]


def test_a_seller_can_only_edit_their_own_products_and_variants(market: Market) -> None:
    alpha, beta = _product(market), _product(market, "beta")
    assert _edit(market, alpha, store="beta", name="Stolen").status_code == 404
    foreign = _edit(market, alpha, skus=_price(beta, 1))
    assert foreign.status_code == 400
    assert _product(market, "beta")["min_price_satang"] == 40_000


def test_bad_values_are_refused(market: Market) -> None:
    product = _product(market)
    for changes in (
        {"name": "  a  "},
        {"skus": _price(product, 0)},
        {"skus": _price(product, 100) * 2},
        {"category_id": str(uuid4())},
    ):
        assert _edit(market, product, **changes).status_code in (400, 404), changes
    assert _product(market) == product


def test_the_price_cannot_drop_below_a_planned_flash_sale(market: Market) -> None:
    now = timezone.now()
    sale = market.admin.post(
        "/api/v1/catalog/admin/flash-sales/",
        {
            "name": "Tomorrow",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=2)).isoformat(),
            "items": [
                {
                    "sku_id": market.sku_ids["alpha"],
                    "sale_price_satang": 80_000,
                    "quota_limit": 5,
                    "per_user_limit": 1,
                }
            ],
        },
        format="json",
    )
    assert sale.status_code == 201, sale.content
    product = _product(market)

    refused = _edit(market, product, name="Not saved", skus=_price(product, 80_000))
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "price_below_flash_sale"
    assert _product(market) == product
    assert _edit(market, product, skus=_price(product, 80_100)).status_code == 200


def test_a_buyer_never_pays_another_price_than_the_one_on_screen(market: Market) -> None:
    _add_to_cart(market.buyer, market.sku_ids["alpha"])
    seen = market.buyer.get("/api/v1/cart/").json()["subtotal_satang"]
    product = _product(market)
    assert _edit(market, product, skus=_price(product, 120_000)).status_code == 200

    refused = _checkout(market.buyer, expected_total_satang=seen)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "order_total_changed"
    assert market.stock("alpha") == (10, 0), "nothing stays reserved"

    now_seen = market.buyer.get("/api/v1/cart/").json()["subtotal_satang"]
    order = _checkout(market.buyer, expected_total_satang=now_seen)
    assert (order.status_code, order.json()["total_satang"]) == (201, 120_000)


def test_an_old_order_keeps_its_name_and_price(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    product = _product(market)
    _edit(market, product, name="Renamed", skus=_price(product, 1_000))
    item = market.get_order(order["id"])["sub_orders"][0]["items"][0]
    assert (item["product_name"], item["unit_price_satang"]) == ("Alpha Product", 100_000)
    assert ProductSkuModel.objects.get(id=market.sku_ids["alpha"]).price_satang == 1_000
