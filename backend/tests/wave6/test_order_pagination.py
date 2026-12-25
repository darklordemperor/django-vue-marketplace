"""Buyer and seller order lists are paginated, stable, and bounded."""

import csv
import io

import pytest
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from tests.wave6.conftest import Market


def _csv_rows(client: APIClient, url: str) -> list[list[str]]:
    res = client.get(url)
    assert res.status_code == 200
    body = b"".join(res.streaming_content).decode()  # type: ignore[attr-defined]
    return list(csv.reader(io.StringIO(body)))


def test_buyer_orders_are_split_into_pages_newest_first(market: Market) -> None:
    placed = [market.place_order({"alpha": 1})["id"] for _ in range(5)]

    pages = [
        market.buyer.get("/api/v1/orders/", {"page": page, "page_size": 2}).json()
        for page in (1, 2, 3)
    ]

    assert [len(p["items"]) for p in pages] == [2, 2, 1]
    assert [o["id"] for p in pages for o in p["items"]] == list(reversed(placed))
    assert {(p["total_count"], p["total_pages"], p["page_size"]) for p in pages} == {(5, 3, 2)}
    assert market.buyer.get("/api/v1/orders/", {"page": 9, "page_size": 2}).json()["items"] == []


def test_seller_sub_orders_are_paged_and_isolated_but_csv_export_is_complete(
    market: Market,
) -> None:
    for _ in range(3):
        market.place_order({"alpha": 1})
    market.place_order({"beta": 1})

    page = (
        market.sellers["alpha"]
        .get("/api/v1/orders/seller/sub-orders/", {"page_size": 2})
        .json()
    )

    assert len(page["items"]) == 2
    assert page["total_count"] == 3
    assert {s["store_name"] for s in page["items"]} == {"Alpha Store"}
    exported = _csv_rows(market.sellers["alpha"], "/api/v1/orders/seller/exports/sub-orders.csv")
    assert len(exported) == 1 + 3


@pytest.mark.parametrize("params", [{"page": "abc"}, {"page_size": "x"}])
def test_non_numeric_page_params_are_rejected(market: Market, params: dict[str, str]) -> None:
    res = market.buyer.get("/api/v1/orders/", params)
    assert res.status_code == 400
    assert "must be an integer" in res.json()["error"]["message"]


def test_page_size_is_capped_and_query_count_does_not_grow(market: Market) -> None:
    from django.db import connection

    market.place_order({"alpha": 1, "beta": 1})
    assert market.buyer.get("/api/v1/orders/", {"page_size": 9999}).json()["page_size"] == 50

    with CaptureQueriesContext(connection) as one_order:
        market.buyer.get("/api/v1/orders/")
    for _ in range(3):
        market.place_order({"alpha": 1, "beta": 1})
    with CaptureQueriesContext(connection) as four_orders:
        market.buyer.get("/api/v1/orders/")

    assert len(four_orders) == len(one_order)
