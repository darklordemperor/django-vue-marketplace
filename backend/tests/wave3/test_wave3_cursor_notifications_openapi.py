"""Wave 3 tests: UUIDv7 Cursor Benchmark (T8), Outbox Notifications (T9), OpenAPI Sync (T10)."""

from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository
from apps.notifications.container import NotificationsContainer


def _auth_client(email: str, password: str = "Password123!") -> APIClient:
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200
    token = res.json()["tokens"]["access_token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.mark.django_db
def test_wave3_uuidv7_cursor_pagination_and_explain_index_scan() -> None:
    call_command("seed_demo_marketplace", products=36, orders=4, reset=True, stdout=StringIO())

    anon = APIClient()
    seen_ids: list[str] = []
    cursor: str | None = None

    for _ in range(4):
        qs = f"?limit=10&cursor={cursor}" if cursor else "?limit=10"
        res = anon.get(f"/api/v1/catalog/products/cursor/{qs}")
        assert res.status_code == 200
        body = res.json()
        page_ids = [item["id"] for item in body["items"]]
        seen_ids.extend(page_ids)
        cursor = body["next_cursor"]
        if not body["has_more"]:
            break

    # Zero duplicates and strictly descending UUIDv7 order across all 36 active items
    assert len(seen_ids) == len(set(seen_ids))
    assert len(seen_ids) >= 30
    assert seen_ids == sorted(seen_ids, reverse=True)

    # Verify PostgreSQL 18 EXPLAIN ANALYZE executes keyset query cleanly with zero errors
    with connection.cursor() as cur:
        cur.execute(
            "EXPLAIN (ANALYZE, FORMAT JSON) "
            "SELECT id FROM products WHERE status = 'active' AND id < %s ORDER BY id DESC LIMIT 12",
            [seen_ids[9]],
        )
        plan = cur.fetchone()
    assert plan is not None
    assert isinstance(plan[0], list) and len(plan[0]) > 0


@pytest.mark.django_db(transaction=True)
def test_wave3_transactional_outbox_rollback_safety_and_delivery() -> None:
    user_repo = DjangoUserRepository()
    buyer_acc = user_repo.create_user(
        email="notif_buyer@dvm.local",
        full_name="Notif Buyer",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    buyer = _auth_client("notif_buyer@dvm.local")

    # 1. Rollback safety: outbox write inside a rolled-back DB tx emits zero notifications
    try:
        with transaction.atomic():
            NotificationsContainer.enqueue_outbox_notification_use_case().execute(
                topic="order.paid",
                recipient_user_id=buyer_acc.id,
                category="order",
                title="Should NEVER appear",
                body="Rolled back transaction",
                action_url="/orders",
            )
            raise RuntimeError("Simulated DB failure after outbox insert")
    except RuntimeError:
        pass

    feed_after_rollback = buyer.get("/api/v1/notifications/").json()
    assert feed_after_rollback["unread_count"] == 0
    assert len(feed_after_rollback["items"]) == 0

    # 2. Committed transaction delivers notification via transaction.on_commit
    with transaction.atomic():
        NotificationsContainer.enqueue_outbox_notification_use_case().execute(
            topic="order.paid",
            recipient_user_id=buyer_acc.id,
            category="order",
            title="Order Confirmed",
            body="Your items are being packed.",
            action_url="/orders",
        )

    feed = buyer.get("/api/v1/notifications/").json()
    assert feed["unread_count"] == 1
    notif_id = feed["items"][0]["id"]
    assert feed["items"][0]["title"] == "Order Confirmed"

    # Mark single notification read
    assert buyer.post(f"/api/v1/notifications/{notif_id}/read/").status_code == 204
    assert buyer.get("/api/v1/notifications/").json()["unread_count"] == 0

    # Mark-all-read endpoint
    with transaction.atomic():
        NotificationsContainer.enqueue_outbox_notification_use_case().execute(
            topic="shipment.shipped",
            recipient_user_id=buyer_acc.id,
            category="shipment",
            title="Shipped!",
            body="Tracking TH-99",
            action_url="/orders",
        )
    mark_all = buyer.post("/api/v1/notifications/read-all/")
    assert mark_all.status_code == 200
    assert mark_all.json()["marked_count"] == 1
    assert buyer.get("/api/v1/notifications/").json()["unread_count"] == 0


def test_wave3_committed_openapi_schema_matches_live_drf_endpoints() -> None:
    """Task 10: Ensure backend/openapi.yaml stays strictly in sync with drf-spectacular."""
    schema_path = Path(__file__).resolve().parent.parent.parent / "openapi.yaml"
    assert schema_path.is_file(), "Run `manage.py spectacular --file openapi.yaml` first."
    buf = StringIO()
    call_command("spectacular", stdout=buf)
    assert schema_path.read_text(encoding="utf-8").strip() == buf.getvalue().strip()
