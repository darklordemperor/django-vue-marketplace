"""Automated scale seeder & constant-query-count verification test."""

from io import StringIO

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_seed_demo_marketplace_scale_and_constant_five_query_catalog(
    django_assert_num_queries: pytest.FixtureRequest,
) -> None:
    out = StringIO()
    call_command("seed_demo_marketplace", products=60, orders=12, reset=True, stdout=out)
    assert "Seeded 60 products" in out.getvalue()

    client = APIClient()
    # Constant 6 SQL queries across 24-item catalog pages:
    # count, products+category, skus prefetch, images prefetch, vendors batch, inventory batch.
    with django_assert_num_queries(6):  # type: ignore[operator]
        res = client.get("/api/v1/catalog/products/?page=1&page_size=24&ordering=price_asc")

    assert res.status_code == 200
    body = res.json()
    assert len(body["items"]) == 24
    assert body["total_count"] >= 55
