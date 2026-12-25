"""Phase 3 domain unit tests & PostgreSQL 18 multi-vendor checkout/payment tests."""

import uuid
from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository
from apps.inventory.domain.entities import StockItem
from apps.inventory.domain.exceptions import InsufficientStockError
from apps.orders.domain.entities import SellerSubOrder
from apps.orders.domain.exceptions import InvalidOrderStateTransitionError
from apps.orders.domain.value_objects import FulfillmentStatus, ShippingAddressSnapshot


def test_phase3_reservation_and_fulfillment_domain_state_machines() -> None:
    now = datetime.now(UTC)
    stock = StockItem(
        id=uuid.uuid7(),
        sku_id=uuid.uuid7(),
        store_id=uuid.uuid7(),
        sku_code="SKU-LOCK-1",
        product_name="DAC",
        available_qty=4,
        reserved_qty=0,
        updated_at=now,
    )
    reserved = stock.reserve_for_checkout(3)
    assert reserved.available_qty == 1
    assert reserved.reserved_qty == 3

    with pytest.raises(InsufficientStockError):
        reserved.reserve_for_checkout(2)

    committed = reserved.commit_reservation(3)
    assert committed.available_qty == 1
    assert committed.reserved_qty == 0

    released = stock.reserve_for_checkout(2).release_reservation(2)
    assert released.available_qty == 4
    assert released.reserved_qty == 0

    addr = ShippingAddressSnapshot(
        recipient_name="Nattapong Buyer",
        phone="0812345678",
        address_line="99 Sukhumvit Rd",
        province="Bangkok",
        postal_code="10110",
    )
    sub = SellerSubOrder(
        id=uuid.uuid7(),
        order_id=uuid.uuid7(),
        order_number="ORD-TEST01",
        buyer_user_id=uuid.uuid7(),
        store_id=uuid.uuid7(),
        store_name="Siam Audio",
        fulfillment_status=FulfillmentStatus.PROCESSING,
        subtotal_satang=100_000,
        tracking_number="",
        shipping_address=addr,
        items=(),
        created_at=now,
        updated_at=now,
    )

    # Cannot jump directly from PROCESSING to SHIPPED
    with pytest.raises(InvalidOrderStateTransitionError):
        sub.advance_fulfillment(
            target_status=FulfillmentStatus.SHIPPED,
            tracking_number="TH123",
        )

    packed = sub.advance_fulfillment(target_status=FulfillmentStatus.PACKED)
    # Shipping requires tracking number
    with pytest.raises(InvalidOrderStateTransitionError):
        packed.advance_fulfillment(target_status=FulfillmentStatus.SHIPPED)

    shipped = packed.advance_fulfillment(
        target_status=FulfillmentStatus.SHIPPED,
        tracking_number="KERRY-TH-8899",
    )
    delivered = shipped.advance_fulfillment(target_status=FulfillmentStatus.DELIVERED)
    assert delivered.fulfillment_status == FulfillmentStatus.DELIVERED
    assert delivered.tracking_number == "KERRY-TH-8899"


def _login(client: APIClient, email: str, password: str = "Password123!") -> str:
    res = client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": password},
        format="json",
    )
    assert res.status_code == 200
    token: str = res.json()["tokens"]["access_token"]
    return token


@pytest.mark.django_db
def test_multi_vendor_cart_merge_atomic_checkout_splitting_payment_fulfillment_and_refund() -> None:
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin@p3.local",
        full_name="Admin",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="vendor1@p3.local",
        full_name="Vendor One",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="vendor2@p3.local",
        full_name="Vendor Two",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="buyer@p3.local",
        full_name="Buyer One",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    client = APIClient()

    # Setup two approved vendors and one category
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login(client, 'vendor1@p3.local')}")
    s1 = client.post("/api/v1/vendors/apply/", {"store_name": "Alpha Electronics"}, format="json")
    store_1_id = s1.json()["id"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login(client, 'vendor2@p3.local')}")
    s2 = client.post("/api/v1/vendors/apply/", {"store_name": "Beta Keyboards"}, format="json")
    store_2_id = s2.json()["id"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login(client, 'admin@p3.local')}")
    for sid in (store_1_id, store_2_id):
        client.post(
            f"/api/v1/vendors/admin/stores/{sid}/review/",
            {"action": "approve"},
            format="json",
        )
    cat = client.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Desk Gear"},
        format="json",
    )
    category_id = cat.json()["id"]

    # Vendor 1 & Vendor 2 each publish 1 SKU
    v1_token = _login(client, "vendor1@p3.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v1_token}")
    p1 = client.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": category_id,
            "name": "4K OLED Monitor",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "OLED-27-BLK",
                    "price_satang": 1_500_000,
                    "initial_stock": 5,
                    "attributes": {"size": "27-inch"},
                }
            ],
        },
        format="json",
    )
    sku_v1_id = p1.json()["skus"][0]["id"]

    v2_token = _login(client, "vendor2@p3.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v2_token}")
    p2 = client.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": category_id,
            "name": "Custom Mechanical Keyboard",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "MECH-75-TACT",
                    "price_satang": 450_000,
                    "initial_stock": 4,
                    "attributes": {"switch": "Tactile"},
                }
            ],
        },
        format="json",
    )
    sku_v2_id = p2.json()["skus"][0]["id"]

    # 1. Guest cart preview -> Buyer login + guest cart merge (clamping 10 -> 4 available!)
    client.credentials()
    preview = client.post(
        "/api/v1/cart/preview/",
        {
            "lines": [
                {"sku_id": sku_v1_id, "quantity": 2},
                {"sku_id": sku_v2_id, "quantity": 1},
            ]
        },
        format="json",
    )
    assert preview.status_code == 200
    assert len(preview.json()["vendor_groups"]) == 2
    assert preview.json()["subtotal_satang"] == 3_450_000

    buyer_token = _login(client, "buyer@p3.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")
    merged = client.post(
        "/api/v1/cart/merge/",
        {
            "lines": [
                {"sku_id": sku_v1_id, "quantity": 2},
                {"sku_id": sku_v2_id, "quantity": 10},
            ]
        },
        format="json",
    )
    assert merged.status_code == 200
    qty_by_sku = {i["sku_id"]: i["quantity"] for i in merged.json()["items"]}
    assert qty_by_sku[sku_v1_id] == 2
    assert qty_by_sku[sku_v2_id] == 4  # clamped to available_qty=4

    # Adjust sku_v2 down to 1 before checkout
    client.put(
        "/api/v1/cart/items/",
        {"sku_id": sku_v2_id, "quantity": 1},
        format="json",
    )

    # 2. Idempotent Multi-Vendor Checkout -> Splits into 2 SellerSubOrders & reserves stock
    checkout_payload = {
        "recipient_name": "Somchai Buyer",
        "phone": "0891112233",
        "address_line": "123 Rama IX Road",
        "province": "Bangkok",
        "postal_code": "10310",
        "idempotency_key": "chk-order-0001",
    }
    order_res = client.post("/api/v1/orders/checkout/", checkout_payload, format="json")
    assert order_res.status_code == 201
    order_body = order_res.json()
    order_id = order_body["id"]
    assert order_body["status"] == "pending_payment"
    assert order_body["total_satang"] == 3_450_000
    assert len(order_body["sub_orders"]) == 2

    # Replay same checkout idempotency_key -> returns identical order without double reservation
    replay_order = client.post("/api/v1/orders/checkout/", checkout_payload, format="json")
    assert replay_order.status_code == 201
    assert replay_order.json()["id"] == order_id

    # Buyer cart was cleared atomically
    cart_after = client.get("/api/v1/cart/")
    assert cart_after.json()["total_items"] == 0

    # Verify Vendor 1 stock shows available=3, reserved=2
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v1_token}")
    v1_stock = client.get("/api/v1/inventory/seller/items/").json()[0]
    assert v1_stock["available_qty"] == 3
    assert v1_stock["reserved_qty"] == 2

    # 3. Simulated Failed Payment -> Order remains pending_payment -> Succeeded Idempotent Payment
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")
    fail_pay = client.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": order_id,
            "idempotency_key": "pay-attempt-fail-1",
            "simulate_outcome": "fail",
        },
        format="json",
    )
    assert fail_pay.status_code == 200
    assert fail_pay.json()["status"] == "failed"
    assert client.get(f"/api/v1/orders/{order_id}/").json()["status"] == "pending_payment"

    ok_pay = client.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": order_id,
            "idempotency_key": "pay-attempt-ok-2",
            "simulate_outcome": "succeed",
        },
        format="json",
    )
    assert ok_pay.status_code == 200
    assert ok_pay.json()["status"] == "succeeded"

    # Idempotent replay of succeeded payment key returns identical payment transaction
    replay_pay = client.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": order_id,
            "idempotency_key": "pay-attempt-ok-2",
            "simulate_outcome": "succeed",
        },
        format="json",
    )
    assert replay_pay.status_code == 200
    assert replay_pay.json()["id"] == ok_pay.json()["id"]

    # Order is PAID, reserved_qty committed to 0, both SellerSubOrders in PROCESSING
    paid_order = client.get(f"/api/v1/orders/{order_id}/").json()
    assert paid_order["status"] == "paid"
    assert all(s["fulfillment_status"] == "processing" for s in paid_order["sub_orders"])

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v1_token}")
    v1_stock_after_pay = client.get("/api/v1/inventory/seller/items/").json()[0]
    assert v1_stock_after_pay["available_qty"] == 3
    assert v1_stock_after_pay["reserved_qty"] == 0

    # 4. Tenant-isolated Seller Fulfillment: Vendor 1 sees ONLY its own SellerSubOrder
    v1_subs = client.get("/api/v1/orders/seller/sub-orders/").json()["items"]
    assert len(v1_subs) == 1
    v1_sub_id = v1_subs[0]["id"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v2_token}")
    # Vendor 2 attempting to pack Vendor 1's sub-order gets 404
    cross_fulfill = client.post(
        f"/api/v1/orders/seller/sub-orders/{v1_sub_id}/fulfillment/",
        {"target_status": "packed"},
        format="json",
    )
    assert cross_fulfill.status_code == 404

    # Vendor 1 packs and ships its sub-order
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v1_token}")
    assert (
        client.post(
            f"/api/v1/orders/seller/sub-orders/{v1_sub_id}/fulfillment/",
            {"target_status": "packed"},
            format="json",
        ).status_code
        == 200
    )
    shipped_res = client.post(
        f"/api/v1/orders/seller/sub-orders/{v1_sub_id}/fulfillment/",
        {"target_status": "shipped", "tracking_number": "TH-FLASH-774411"},
        format="json",
    )
    assert shipped_res.status_code == 200
    assert shipped_res.json()["tracking_number"] == "TH-FLASH-774411"

    # 5. Refund paid order (before delivery) -> restocks both vendors' SKUs atomically!
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")
    refund_res = client.post(f"/api/v1/payments/orders/{order_id}/refund/", format="json")
    assert refund_res.status_code == 200
    assert refund_res.json()["status"] == "refunded"

    refunded_order = client.get(f"/api/v1/orders/{order_id}/").json()
    assert refunded_order["status"] == "refunded"

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {v1_token}")
    v1_stock_restored = client.get("/api/v1/inventory/seller/items/").json()[0]
    assert v1_stock_restored["available_qty"] == 5
