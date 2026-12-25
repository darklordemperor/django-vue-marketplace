"""Phase 4 integration tests: Redis 8, cache invalidation, Celery expiry, & PG18 analytics."""

from datetime import UTC, datetime, timedelta
from io import StringIO

import pytest
import redis
from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository
from apps.orders.infrastructure.persistence.models import OrderModel
from apps.orders.tasks import expire_overdue_orders_task


def test_live_redis8_container_ping() -> None:
    """Verify the configured Redis 8 broker/cache container responds to PING."""
    client = redis.Redis.from_url(settings.REDIS_URL)
    assert client.ping() is True


def _login(client: APIClient, email: str, password: str = "Password123!") -> str:
    res = client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": password},
        format="json",
    )
    assert res.status_code == 200
    token: str = res.json()["tokens"]["access_token"]
    return token


@pytest.mark.django_db(transaction=True)
def test_category_cache_hit_zero_queries_and_write_invalidation(
    django_assert_num_queries: pytest.FixtureRequest,
) -> None:
    cache.clear()
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin_cache@p4.local",
        full_name="Admin",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    client = APIClient()
    admin_token = _login(client, "admin_cache@p4.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")

    client.post("/api/v1/catalog/admin/categories/", {"name": "Cameras"}, format="json")

    # First public read warms cache
    client.credentials()
    first = client.get("/api/v1/catalog/categories/")
    assert first.status_code == 200
    assert len(first.json()) == 1

    # Second public read hits cache -> 0 PostgreSQL queries!
    with django_assert_num_queries(0):  # type: ignore[operator]
        cached_res = client.get("/api/v1/catalog/categories/")
    assert len(cached_res.json()) == 1

    # Creating a second category invalidates cache immediately
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")
    client.post("/api/v1/catalog/admin/categories/", {"name": "Lenses"}, format="json")

    client.credentials()
    refreshed = client.get("/api/v1/catalog/categories/")
    assert [c["name"] for c in refreshed.json()] == ["Cameras", "Lenses"]


@pytest.mark.django_db
def test_celery_overdue_reservation_expiry_cli_and_seller_admin_analytics() -> None:
    cache.clear()
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin@p4.local",
        full_name="Admin",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="seller@p4.local",
        full_name="Seller",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="buyer@p4.local",
        full_name="Buyer",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    client = APIClient()

    # Setup approved seller store + category + 1 product SKU (initial stock = 5)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login(client, 'seller@p4.local')}")
    store_id = client.post(
        "/api/v1/vendors/apply/",
        {"store_name": "Phuket Drone Works"},
        format="json",
    ).json()["id"]

    admin_token = _login(client, "admin@p4.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")
    client.post(
        f"/api/v1/vendors/admin/stores/{store_id}/review/",
        {"action": "approve"},
        format="json",
    )
    cat_id = client.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Drones"},
        format="json",
    ).json()["id"]

    seller_token = _login(client, "seller@p4.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_token}")
    prod = client.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "CineWhoop 4K Drone",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "DRONE-4K-PRO",
                    "price_satang": 2_000_000,
                    "initial_stock": 5,
                    "attributes": {"battery": "6S"},
                }
            ],
        },
        format="json",
    ).json()
    sku_id = prod["skus"][0]["id"]

    # Order 1: Buyer purchases 2 units and pays -> available=3, reserved=0, revenue=4,000,000
    buyer_token = _login(client, "buyer@p4.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")
    client.put("/api/v1/cart/items/", {"sku_id": sku_id, "quantity": 2}, format="json")
    ord1 = client.post(
        "/api/v1/orders/checkout/",
        {
            "recipient_name": "Buyer P4",
            "phone": "0812223333",
            "address_line": "10 Beach Rd",
            "province": "Phuket",
            "postal_code": "83000",
            "idempotency_key": "p4-order-paid-1",
        },
        format="json",
    ).json()
    client.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": ord1["id"],
            "idempotency_key": "p4-pay-ok-1",
            "simulate_outcome": "succeed",
        },
        format="json",
    )

    # Order 2: Buyer reserves 2 more units without paying -> available=1, reserved=2
    client.put("/api/v1/cart/items/", {"sku_id": sku_id, "quantity": 2}, format="json")
    ord2 = client.post(
        "/api/v1/orders/checkout/",
        {
            "recipient_name": "Buyer P4",
            "phone": "0812223333",
            "address_line": "10 Beach Rd",
            "province": "Phuket",
            "postal_code": "83000",
            "idempotency_key": "p4-order-unpaid-2",
        },
        format="json",
    ).json()

    # Age Order 2's reservation_expires_at into the past so it is overdue
    OrderModel.objects.filter(id=ord2["id"]).update(
        reservation_expires_at=datetime.now(UTC) - timedelta(minutes=2)
    )

    # Check Admin Analytics BEFORE sweep -> overdue_unpaid_orders_count == 1
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")
    admin_before = client.get("/api/v1/orders/admin/analytics/").json()
    assert admin_before["paid_gmv_satang"] == 4_000_000
    assert admin_before["paid_orders_count"] == 1
    assert admin_before["overdue_unpaid_orders_count"] == 1
    assert admin_before["approved_stores_count"] == 1
    assert admin_before["active_products_count"] == 1

    # Run Celery task -> expires Order 2, restores 2 units back to available_qty (1 -> 3)!
    task_res = expire_overdue_orders_task.delay()
    sweep_payload = task_res.get()
    assert sweep_payload["expired_count"] == 1
    assert ord2["order_number"] in sweep_payload["expired_order_numbers"]

    # Second sweep via CLI management command is idempotent (0 remaining overdue orders)
    out = StringIO()
    call_command("expire_overdue_orders", stdout=out)
    assert "Expired 0 overdue unpaid orders" in out.getvalue()

    # Verify Seller Analytics AFTER sweep -> available=3 (low stock <=3!), reserved=0, revenue=4M
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_token}")
    seller_kpis = client.get("/api/v1/orders/seller/analytics/").json()
    assert seller_kpis["gross_paid_revenue_satang"] == 4_000_000
    assert seller_kpis["awaiting_fulfillment_count"] == 1
    assert seller_kpis["cancelled_or_refunded_count"] == 1
    assert seller_kpis["total_available_units"] == 3
    assert seller_kpis["total_reserved_units"] == 0
    assert seller_kpis["low_stock_skus_count"] == 1
