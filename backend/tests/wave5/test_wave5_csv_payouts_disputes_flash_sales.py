"""Wave 5 End-to-End Integration Tests: Tasks 13, 14, 15, and 16."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterCustomerCommand
from apps.accounts.container import AccountsContainer
from apps.accounts.domain.value_objects import UserRole
from apps.catalog.application.dto import (
    CreateCategoryCommand,
    CreateSellerProductCommand,
    CreateSkuInput,
)
from apps.catalog.container import CatalogContainer
from apps.vendors.application.dto import ApplyForVendorCommand, ReviewVendorStoreCommand
from apps.vendors.container import VendorsContainer
from apps.vendors.domain.value_objects import VendorReviewAction


def _login(client: APIClient, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert resp.status_code == 200, resp.json()
    return str(resp.json()["tokens"]["access_token"])


def _seed_actors_and_product(prefix: str) -> dict[str, object]:
    pw = "Wave5StrongPass!99"
    admin = AccountsContainer.register_customer_use_case().execute(
        RegisterCustomerCommand(
            email=f"{prefix}_admin@example.com",
            password=pw,
            full_name="Wave5 Admin",
        )
    ).user
    AccountsContainer.assign_platform_role(user_id=admin.id, role=UserRole.ADMIN)
    seller = AccountsContainer.register_customer_use_case().execute(
        RegisterCustomerCommand(
            email=f"{prefix}_seller@example.com",
            password=pw,
            full_name="Wave5 Seller",
        )
    ).user
    buyer = AccountsContainer.register_customer_use_case().execute(
        RegisterCustomerCommand(
            email=f"{prefix}_buyer@example.com",
            password=pw,
            full_name="Wave5 Buyer",
        )
    ).user
    store = VendorsContainer.apply_for_vendor_use_case().execute(
        ApplyForVendorCommand(
            owner_user_id=seller.id,
            store_name=f"{prefix} Store",
            slug=f"{prefix}-store",
            description="Wave 5 verified store",
        )
    )
    VendorsContainer.review_vendor_store_use_case().execute(
        ReviewVendorStoreCommand(
            store_id=store.id,
            action=VendorReviewAction.APPROVE,
        )
    )
    cat = CatalogContainer.create_category_use_case().execute(
        CreateCategoryCommand(name=f"{prefix} Audio", slug=f"{prefix}-audio")
    )
    product = CatalogContainer.create_seller_product_use_case().execute(
        CreateSellerProductCommand(
            actor_user_id=seller.id,
            category_id=cat.id,
            name=f"{prefix} DAC Amp",
            slug=f"{prefix}-dac-amp",
            description="Reference studio DAC",
            publish_immediately=True,
            skus=(
                CreateSkuInput(
                    sku_code=f"{prefix.upper()}-DAC-01",
                    price_satang=100_000,
                    initial_stock=10,
                    attributes={"finish": "Anodized Black"},
                ),
            ),
        )
    )
    return {
        "pw": pw,
        "admin": admin,
        "seller": seller,
        "buyer": buyer,
        "store": store,
        "category": cat,
        "product": product,
        "sku_id": product.skus[0].id,
    }


def _place_pay_and_deliver(
    *,
    buyer_client: APIClient,
    seller_client: APIClient,
    sku_id: UUID,
    qty: int,
    idem: str,
) -> tuple[str, str]:
    buyer_client.put(
        "/api/v1/cart/items/",
        {"sku_id": str(sku_id), "quantity": qty},
        format="json",
    )
    order_resp = buyer_client.post(
        "/api/v1/orders/checkout/",
        {
            "idempotency_key": idem,
            "recipient_name": "Wave5 Buyer",
            "phone": "0812345678",
            "address_line": "88 Sukhumvit Rd",
            "province": "Bangkok",
            "postal_code": "10110",
        },
        format="json",
    )
    assert order_resp.status_code == 201, order_resp.json()
    order_id = str(order_resp.json()["id"])
    sub_order_id = str(order_resp.json()["sub_orders"][0]["id"])

    pay_resp = buyer_client.post(
        "/api/v1/payments/checkout/",
        {
            "order_id": order_id,
            "idempotency_key": f"pay-{idem}",
            "simulate_outcome": "succeed",
        },
        format="json",
    )
    assert pay_resp.status_code == 200, pay_resp.json()

    for next_status, tracking in [
        ("packed", ""),
        ("shipped", "TH-WAVE5-999"),
        ("delivered", ""),
    ]:
        adv = seller_client.post(
            f"/api/v1/orders/seller/sub-orders/{sub_order_id}/fulfillment/",
            {"target_status": next_status, "tracking_number": tracking},
            format="json",
        )
        assert adv.status_code == 200, adv.json()
    return order_id, sub_order_id


@pytest.mark.django_db
def test_task13_seller_csv_bulk_import_and_streaming_exports() -> None:
    ctx = _seed_actors_and_product("t13")
    seller_client = APIClient()
    seller_token = _login(seller_client, "t13_seller@example.com", str(ctx["pw"]))
    seller_client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_token}")

    csv_payload = (
        "name,category_slug,sku_code,price_thb,initial_stock,description,attributes\n"
        "Studio Boom Arm,t13-audio,T13-BOOM-01,1490.00,15,Heavy duty arm,color=Slate;mount=Desk\n"
        "Broken Item,nonexistent-cat,T13-BAD-01,500.00,5,Should fail,\n"
    )
    imp = seller_client.post(
        "/api/v1/catalog/seller/imports/",
        {"filename": "batch-1.csv", "csv_text": csv_payload},
        format="json",
    )
    assert imp.status_code == 201, imp.json()
    body = imp.json()
    assert body["status"] == "completed"
    assert body["total_rows"] == 2
    assert body["imported_count"] == 1
    assert body["failed_count"] == 1
    assert len(body["row_errors"]) == 1
    assert body["row_errors"][0]["row_number"] == 3

    jobs = seller_client.get("/api/v1/catalog/seller/imports/")
    assert jobs.status_code == 200
    assert len(jobs.json()) >= 1

    exp_products = seller_client.get("/api/v1/catalog/seller/exports/products.csv")
    assert exp_products.status_code == 200
    assert "text/csv" in exp_products["Content-Type"]
    csv_out = b"".join(exp_products.streaming_content).decode("utf-8")
    assert "T13-BOOM-01" in csv_out
    assert "1490.00" in csv_out

    exp_orders = seller_client.get("/api/v1/orders/seller/exports/sub-orders.csv")
    assert exp_orders.status_code == 200
    orders_csv = b"".join(exp_orders.streaming_content).decode("utf-8")
    assert "order_number,fulfillment_status" in orders_csv


@pytest.mark.django_db
def test_task14_commission_escrow_ledger_and_seller_payout_settlement() -> None:
    ctx = _seed_actors_and_product("t14")
    buyer_client, seller_client, admin_client = APIClient(), APIClient(), APIClient()
    buyer_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(buyer_client, 't14_buyer@example.com', str(ctx['pw']))}"
    )
    seller_client.credentials(
        HTTP_AUTHORIZATION=(
            f"Bearer {_login(seller_client, 't14_seller@example.com', str(ctx['pw']))}"
        )
    )
    admin_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(admin_client, 't14_admin@example.com', str(ctx['pw']))}"
    )

    order_id, sub_order_id = _place_pay_and_deliver(
        buyer_client=buyer_client,
        seller_client=seller_client,
        sku_id=ctx["sku_id"],  # type: ignore[arg-type]
        qty=1,
        idem="wave5-task14-order-1",
    )
    received = buyer_client.post(
        f"/api/v1/orders/{order_id}/sub-orders/{sub_order_id}/confirm-receipt/"
    )
    assert received.status_code == 200, received.json()

    wallet = seller_client.get("/api/v1/payouts/seller/wallet/")
    assert wallet.status_code == 200, wallet.json()
    w = wallet.json()
    assert w["gross_earned_satang"] == 100_000
    assert w["platform_fees_satang"] == 5_000
    assert w["available_balance_satang"] == 95_000
    assert len(w["entries"]) == 2

    req = seller_client.post(
        "/api/v1/payouts/seller/requests/",
        {"amount_satang": 95_000, "bank_account_label": "KBANK •••• 4421"},
        format="json",
    )
    assert req.status_code == 201, req.json()
    payout_id = req.json()["id"]

    # Second request exceeds remaining 0 balance -> 400 or 409
    overdraw = seller_client.post(
        "/api/v1/payouts/seller/requests/",
        {"amount_satang": 100, "bank_account_label": "KBANK •••• 4421"},
        format="json",
    )
    assert overdraw.status_code in {400, 409}

    # Admin approves & settles payout
    rev = admin_client.post(
        f"/api/v1/payouts/admin/requests/{payout_id}/review/",
        {"action": "approve", "admin_notes": "Transferred via PromptPay"},
        format="json",
    )
    assert rev.status_code == 200, rev.json()
    assert rev.json()["status"] == "paid"

    wallet_after = seller_client.get("/api/v1/payouts/seller/wallet/").json()
    assert wallet_after["available_balance_satang"] == 0
    assert wallet_after["paid_out_satang"] == 95_000


@pytest.mark.django_db
def test_task15_post_delivery_rma_dispute_refund_and_payout_clawback() -> None:
    ctx = _seed_actors_and_product("t15")
    buyer_client, seller_client, admin_client = APIClient(), APIClient(), APIClient()
    buyer_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(buyer_client, 't15_buyer@example.com', str(ctx['pw']))}"
    )
    seller_client.credentials(
        HTTP_AUTHORIZATION=(
            f"Bearer {_login(seller_client, 't15_seller@example.com', str(ctx['pw']))}"
        )
    )
    admin_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(admin_client, 't15_admin@example.com', str(ctx['pw']))}"
    )

    order_id, sub_order_id = _place_pay_and_deliver(
        buyer_client=buyer_client,
        seller_client=seller_client,
        sku_id=ctx["sku_id"],  # type: ignore[arg-type]
        qty=1,
        idem="wave5-task15-order-1",
    )

    opened = buyer_client.post(
        f"/api/v1/orders/{order_id}/sub-orders/{sub_order_id}/dispute/",
        {"reason": "Unit arrived with scratched aluminum chassis.", "evidence_url": ""},
        format="json",
    )
    assert opened.status_code == 201, opened.json()
    dispute_id = opened.json()["id"]
    assert opened.json()["status"] == "open"

    responded = seller_client.post(
        f"/api/v1/orders/seller/disputes/{dispute_id}/respond/",
        {"seller_response": "We accept return and approve full refund."},
        format="json",
    )
    assert responded.status_code == 200, responded.json()
    assert responded.json()["status"] == "seller_responded"

    resolved = admin_client.post(
        f"/api/v1/orders/admin/disputes/{dispute_id}/resolve/",
        {"decision": "approve_refund", "admin_notes": "Verified photo evidence."},
        format="json",
    )
    assert resolved.status_code == 200, resolved.json()
    assert resolved.json()["status"] == "approved_refund"
    assert resolved.json()["refund_amount_satang"] == 100_000

    # Verify seller wallet received refund_clawback entry
    wallet = seller_client.get("/api/v1/payouts/seller/wallet/").json()
    entry_types = [e["entry_type"] for e in wallet["entries"]]
    assert "refund_clawback" in entry_types
    assert wallet["available_balance_satang"] <= 0


@pytest.mark.django_db
def test_task16_flash_sale_time_window_pricing_and_redis_atomic_quota_gate() -> None:
    cache.clear()
    ctx = _seed_actors_and_product("t16")
    buyer_client, admin_client = APIClient(), APIClient()
    buyer_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(buyer_client, 't16_buyer@example.com', str(ctx['pw']))}"
    )
    admin_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {_login(admin_client, 't16_admin@example.com', str(ctx['pw']))}"
    )

    now = datetime.now(UTC)
    created = admin_client.post(
        "/api/v1/catalog/admin/flash-sales/",
        {
            "name": "Midnight Studio Drop",
            "starts_at": (now - timedelta(minutes=5)).isoformat(),
            "ends_at": (now + timedelta(hours=2)).isoformat(),
            "items": [
                {
                    "sku_id": str(ctx["sku_id"]),
                    "sale_price_satang": 50_000,
                    "quota_limit": 2,
                    "per_user_limit": 2,
                }
            ],
        },
        format="json",
    )
    assert created.status_code == 201, created.json()

    active = APIClient().get("/api/v1/catalog/flash-sales/active/")
    assert active.status_code == 200
    deals = [d for d in active.json() if d["sku_id"] == str(ctx["sku_id"])]
    assert len(deals) == 1
    assert deals[0]["discount_percent"] == 50
    assert deals[0]["remaining_quota"] == 2

    # Checkout 2 units at flash price (50,000 * 2 = 100,000 satang instead of 200,000!)
    buyer_client.put(
        "/api/v1/cart/items/",
        {"sku_id": str(ctx["sku_id"]), "quantity": 2},
        format="json",
    )
    order1 = buyer_client.post(
        "/api/v1/orders/checkout/",
        {
            "idempotency_key": "wave5-flash-order-1",
            "recipient_name": "Flash Buyer",
            "phone": "0812345678",
            "address_line": "88 Sukhumvit Rd",
            "province": "Bangkok",
            "postal_code": "10110",
        },
        format="json",
    )
    assert order1.status_code == 201, order1.json()
    assert order1.json()["total_satang"] == 100_000

    # Quota (2) is now exhausted -> next checkout for 1 unit must fail with 409!
    buyer_client.put(
        "/api/v1/cart/items/",
        {"sku_id": str(ctx["sku_id"]), "quantity": 1},
        format="json",
    )
    order2 = buyer_client.post(
        "/api/v1/orders/checkout/",
        {
            "idempotency_key": "wave5-flash-order-2",
            "recipient_name": "Flash Buyer",
            "phone": "0812345678",
            "address_line": "88 Sukhumvit Rd",
            "province": "Bangkok",
            "postal_code": "10110",
        },
        format="json",
    )
    assert order2.status_code == 409, order2.json()
