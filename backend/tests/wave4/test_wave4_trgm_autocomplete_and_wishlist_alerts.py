"""Wave 4 tests: PG18 FTS + pg_trgm typo search/autocomplete (T11) & Wishlist Alerts (T12)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository


def _auth_client(email: str, password: str = "Password123!") -> APIClient:
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200
    token = res.json()["tokens"]["access_token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.mark.django_db(transaction=True)
def test_task11_pg_trgm_typo_search_autocomplete_and_task12_wishlist_back_in_stock_alert() -> None:
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin_w4@dvm.local",
        full_name="Admin W4",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="seller_w4@dvm.local",
        full_name="Seller W4",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="buyer_w4@dvm.local",
        full_name="Buyer W4",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    admin = _auth_client("admin_w4@dvm.local")
    seller = _auth_client("seller_w4@dvm.local")
    buyer = _auth_client("buyer_w4@dvm.local")

    store_id = seller.post(
        "/api/v1/vendors/apply/",
        {"store_name": "Ari Gear Lab", "slug": "ari-gear-lab-w4", "description": "Peripherals"},
        format="json",
    ).json()["id"]
    assert (
        admin.post(
            f"/api/v1/vendors/admin/stores/{store_id}/review/",
            {"action": "approve"},
            format="json",
        ).status_code
        == 200
    )
    seller = _auth_client("seller_w4@dvm.local")

    cat_id = admin.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Keyboards", "slug": "keyboards-w4"},
        format="json",
    ).json()["id"]

    # Create an out-of-stock mechanical keyboard (initial_stock = 0)
    prod = seller.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "Precision Mechanical Keyboard Pro",
            "description": "Hot-swappable aluminum gasket keyboard",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "W4-KBD-01",
                    "price_satang": 550000,
                    "initial_stock": 0,
                    "attributes": {"switch": "Linear"},
                }
            ],
        },
        format="json",
    ).json()
    product_id = prod["id"]
    sku_id = prod["skus"][0]["id"]

    # --- TASK 11: Typo-tolerant pg_trgm search & autocomplete ("keybord" -> "Keyboard") ---
    anon = APIClient()
    typo_res = anon.get("/api/v1/catalog/products/?q=keybord")
    assert typo_res.status_code == 200
    assert typo_res.json()["total_count"] == 1
    assert typo_res.json()["items"][0]["name"] == "Precision Mechanical Keyboard Pro"

    ac_res = anon.get("/api/v1/catalog/autocomplete/?q=keybord&limit=5")
    assert ac_res.status_code == 200
    suggestions = ac_res.json()
    assert len(suggestions) == 1
    assert suggestions[0]["slug"] == prod["slug"]

    # --- TASK 12: Wishlist + Back-in-Stock Outbox Notification ---
    wish_add = buyer.post(
        f"/api/v1/catalog/wishlist/{product_id}/",
        {"notify_back_in_stock": True},
        format="json",
    )
    assert wish_add.status_code == 200
    assert wish_add.json()["notify_back_in_stock"] is True

    wish_list = buyer.get("/api/v1/catalog/wishlist/").json()
    assert len(wish_list) == 1
    assert wish_list[0]["product"]["id"] == product_id

    # Seller restocks from 0 -> 5 units: triggers back-in-stock outbox alert!
    restock = seller.post(
        f"/api/v1/inventory/seller/skus/{sku_id}/adjust/",
        {"delta_qty": 5, "reason": "New factory batch arrived"},
        format="json",
    )
    assert restock.status_code == 200

    feed = buyer.get("/api/v1/notifications/").json()
    assert feed["unread_count"] == 1
    assert "Back in stock: Precision Mechanical Keyboard Pro" in feed["items"][0]["title"]

    # Remove from wishlist cleanly
    assert buyer.delete(f"/api/v1/catalog/wishlist/{product_id}/").status_code == 204
    assert buyer.get("/api/v1/catalog/wishlist/").json() == []
