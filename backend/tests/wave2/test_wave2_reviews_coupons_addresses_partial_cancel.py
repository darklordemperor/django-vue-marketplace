"""Wave 2 integration tests: Reviews (T4), Coupons (T5), Address Book (T6), Partial Cancel (T7)."""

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


@pytest.mark.django_db
def test_wave2_addresses_coupons_partial_cancel_refund_and_verified_reviews() -> None:
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin_w2@dvm.local",
        full_name="Admin W2",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="seller_a_w2@dvm.local",
        full_name="Seller A",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="seller_b_w2@dvm.local",
        full_name="Seller B",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="buyer_w2@dvm.local",
        full_name="Buyer W2",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    admin = _auth_client("admin_w2@dvm.local")
    seller_a = _auth_client("seller_a_w2@dvm.local")
    seller_b = _auth_client("seller_b_w2@dvm.local")
    buyer = _auth_client("buyer_w2@dvm.local")

    # Approve 2 stores
    s_a_id = seller_a.post(
        "/api/v1/vendors/apply/",
        {"store_name": "Alpha Audio", "slug": "alpha-audio-w2", "description": "Audio"},
        format="json",
    ).json()["id"]
    s_b_id = seller_b.post(
        "/api/v1/vendors/apply/",
        {"store_name": "Beta Keyboards", "slug": "beta-keyboards-w2", "description": "Boards"},
        format="json",
    ).json()["id"]
    assert admin.post(
        f"/api/v1/vendors/admin/stores/{s_a_id}/review/", {"action": "approve"}, format="json"
    ).status_code == 200
    assert admin.post(
        f"/api/v1/vendors/admin/stores/{s_b_id}/review/", {"action": "approve"}, format="json"
    ).status_code == 200
    seller_a = _auth_client("seller_a_w2@dvm.local")
    seller_b = _auth_client("seller_b_w2@dvm.local")

    cat_id = admin.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Studio Gear", "slug": "studio-gear-w2"},
        format="json",
    ).json()["id"]

    prod_a = seller_a.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "Alpha DAC",
            "publish_immediately": True,
            "skus": [{"sku_code": "W2-DAC-1", "price_satang": 33333, "initial_stock": 10}],
        },
        format="json",
    ).json()
    prod_b = seller_b.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "Beta Keycap Set",
            "publish_immediately": True,
            "skus": [{"sku_code": "W2-CAP-1", "price_satang": 66667, "initial_stock": 10}],
        },
        format="json",
    ).json()
    sku_a_id = prod_a["skus"][0]["id"]
    sku_b_id = prod_b["skus"][0]["id"]

    # --- TASK 6: Saved Shipping Address Book with PostgreSQL Partial Unique Default ---
    addr1 = buyer.post(
        "/api/v1/auth/addresses/",
        {
            "label": "Home",
            "recipient_name": "Buyer W2",
            "phone": "0891112222",
            "address_line": "101 Sukhumvit Rd",
            "district": "Watthana",
            "province": "Bangkok",
            "postal_code": "10110",
            "is_default": True,
        },
        format="json",
    )
    assert addr1.status_code == 201
    assert addr1.json()["is_default"] is True

    addr2 = buyer.post(
        "/api/v1/auth/addresses/",
        {
            "label": "Office",
            "recipient_name": "Buyer W2",
            "phone": "0893334444",
            "address_line": "88 Silom Rd",
            "district": "Bang Rak",
            "province": "Bangkok",
            "postal_code": "10500",
            "is_default": True,
        },
        format="json",
    )
    assert addr2.status_code == 201
    all_addrs = buyer.get("/api/v1/auth/addresses/").json()
    assert len(all_addrs) == 2
    assert sum(1 for a in all_addrs if a["is_default"]) == 1

    # --- TASK 5: Multi-Vendor Promo Code & Exact Satang Allocation ---
    c_res = admin.post(
        "/api/v1/orders/admin/coupons/",
        {
            "code": "SAVE100",
            "discount_type": "fixed_satang",
            "discount_value": 10000,
            "min_order_satang": 50000,
            "max_uses": 5,
        },
        format="json",
    )
    assert c_res.status_code == 201

    assert (
        buyer.put(
            "/api/v1/cart/items/",
            {"sku_id": sku_a_id, "quantity": 1},
            format="json",
        ).status_code
        == 200
    )
    assert (
        buyer.put(
            "/api/v1/cart/items/",
            {"sku_id": sku_b_id, "quantity": 1},
            format="json",
        ).status_code
        == 200
    )

    preview = buyer.post(
        "/api/v1/orders/coupons/preview/", {"coupon_code": "save100"}, format="json"
    )
    assert preview.status_code == 200
    assert preview.json()["subtotal_satang"] == 100000
    assert preview.json()["discount_satang"] == 10000
    assert preview.json()["final_total_satang"] == 90000

    order_res = buyer.post(
        "/api/v1/orders/checkout/",
        {
            "recipient_name": "Buyer W2",
            "phone": "0893334444",
            "address_line": "88 Silom Rd",
            "province": "Bangkok",
            "postal_code": "10500",
            "idempotency_key": "wave2-checkout-key-01",
            "coupon_code": "SAVE100",
        },
        format="json",
    )
    assert order_res.status_code == 201
    order = order_res.json()
    assert order["coupon_code"] == "SAVE100"
    assert order["discount_satang"] == 10000
    assert order["total_satang"] == 90000
    # Largest-remainder check: sum of per-store satang discounts MUST equal 10000 exactly!
    assert sum(s["discount_satang"] for s in order["sub_orders"]) == 10000

    # Pay order
    pay_res = buyer.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": order["id"],
            "idempotency_key": "wave2-pay-key-01",
            "simulate_outcome": "succeed",
        },
        format="json",
    )
    assert pay_res.status_code == 200

    sub_by_store = {s["store_id"]: s for s in order["sub_orders"]}
    sub_a = sub_by_store[s_a_id]
    sub_b = sub_by_store[s_b_id]

    # --- TASK 7: Partial Sub-Order Cancel (Store B) & Idempotent Partial Refund ---
    partial_cancel = buyer.post(
        f"/api/v1/orders/{order['id']}/sub-orders/{sub_b['id']}/cancel/",
        format="json",
    )
    assert partial_cancel.status_code == 200
    pc_data = partial_cancel.json()
    assert pc_data["status"] == "paid"  # Store A is still active & paid!
    pc_subs = {s["id"]: s for s in pc_data["sub_orders"]}
    assert pc_subs[sub_b["id"]]["fulfillment_status"] == "refunded"
    assert pc_subs[sub_a["id"]]["fulfillment_status"] == "processing"

    # Verify Store B SKU stock was restocked back to 10
    detail_b = APIClient().get(f"/api/v1/catalog/products/{prod_b['slug']}/").json()
    assert detail_b["skus"][0]["available_qty"] == 10

    # Verify partial refund transaction recorded in payments
    txs = buyer.get(f"/api/v1/payments/orders/{order['id']}/").json()
    refund_txs = [t for t in txs if t["status"] == "refunded"]
    assert len(refund_txs) == 1
    assert refund_txs[0]["amount_satang"] == sub_b["subtotal_satang"] - sub_b["discount_satang"]

    # --- TASK 4: Verified Buyer Review (blocked before DELIVERED, allowed after DELIVERED) ---
    early_review = buyer.post(
        f"/api/v1/reviews/products/{prod_a['id']}/",
        {"rating": 5, "title": "Too early", "comment": "Not delivered yet"},
        format="json",
    )
    assert early_review.status_code == 403

    # Seller A fulfills Store A sub-order: processing -> packed -> shipped -> delivered
    for step_payload in (
        {"target_status": "packed"},
        {"target_status": "shipped", "tracking_number": "TH-EMS-9988"},
        {"target_status": "delivered"},
    ):
        adv = seller_a.post(
            f"/api/v1/orders/seller/sub-orders/{sub_a['id']}/fulfillment/",
            step_payload,
            format="json",
        )
        assert adv.status_code == 200

    # Now verified buyer review succeeds!
    rev_res = buyer.post(
        f"/api/v1/reviews/products/{prod_a['id']}/",
        {
            "rating": 5,
            "title": "Crystal clear DAC",
            "comment": "Zero noise floor and fast shipping.",
        },
        format="json",
    )
    assert rev_res.status_code == 201
    assert rev_res.json()["buyer_name"] == "Buyer W2"

    # Duplicate review rejected with 409
    dup_rev = buyer.post(
        f"/api/v1/reviews/products/{prod_a['id']}/",
        {"rating": 4, "title": "Second try", "comment": "Should fail duplicate constraint."},
        format="json",
    )
    assert dup_rev.status_code == 409

    overview = APIClient().get(f"/api/v1/reviews/products/{prod_a['id']}/").json()
    assert overview["review_count"] == 1
    assert overview["average_rating"] == 5.0
