"""Phase 2 domain unit tests and PostgreSQL 18 integration tests."""

import uuid
from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository
from apps.catalog.domain.value_objects import SkuCode
from apps.inventory.domain.entities import StockItem
from apps.inventory.domain.exceptions import InsufficientStockError, StockItemNotFoundError
from apps.vendors.domain.entities import VendorStore
from apps.vendors.domain.exceptions import InvalidVendorTransitionError, VendorStoreNotApprovedError
from apps.vendors.domain.value_objects import VendorStatus
from shared_kernel.domain.exceptions import ValidationDomainError


def test_phase2_pure_domain_invariants() -> None:
    # SkuCode normalization & validation
    assert SkuCode("  iph17-pro_256gb ").value == "IPH17-PRO_256GB"
    with pytest.raises(ValidationDomainError):
        SkuCode("x")

    # VendorStore state transitions
    now = datetime.now(UTC)
    pending_store = VendorStore(
        id=uuid.uuid7(),
        owner_user_id=uuid.uuid7(),
        store_name="Siam Tech",
        slug="siam-tech",
        description="Gadgets",
        status=VendorStatus.PENDING,
        rejection_reason="",
        created_at=now,
        updated_at=now,
    )
    with pytest.raises(VendorStoreNotApprovedError):
        pending_store.ensure_approved()

    approved_store = pending_store.approve()
    approved_store.ensure_approved()

    with pytest.raises(InvalidVendorTransitionError):
        approved_store.suspend("no")

    suspended_store = approved_store.suspend("Policy review pending")
    assert suspended_store.status == VendorStatus.SUSPENDED

    # StockItem non-negative & tenant guards
    stock = StockItem(
        id=uuid.uuid7(),
        sku_id=uuid.uuid7(),
        store_id=approved_store.id,
        sku_code="SKU-001",
        product_name="Keyboard",
        available_qty=5,
        reserved_qty=0,
        updated_at=now,
    )
    with pytest.raises(StockItemNotFoundError):
        stock.ensure_owned_by(uuid.uuid7())

    with pytest.raises(InsufficientStockError):
        stock.apply_manual_adjustment(-6)

    assert stock.apply_manual_adjustment(10).available_qty == 15


def _login_token(client: APIClient, email: str, password: str = "Password123!") -> str:
    res = client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": password},
        format="json",
    )
    assert res.status_code == 200
    token: str = res.json()["tokens"]["access_token"]
    return token


@pytest.mark.django_db
def test_vendor_onboarding_admin_approval_catalog_jsonb_skus_and_tenant_isolation(
    django_assert_num_queries: pytest. FixtureRequest,
) -> None:
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin@dvm.local",
        full_name="Platform Admin",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="seller_a@dvm.local",
        full_name="Applicant A",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    user_repo.create_user(
        email="seller_b@dvm.local",
        full_name="Applicant B",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    client = APIClient()

    # 1. Applicant A & B apply for vendor stores
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login_token(client, 'seller_a@dvm.local')}")
    apply_a = client.post(
        "/api/v1/vendors/apply/",
        {
            "store_name": "Bangkok Audio Lab",
            "description": "Hi-Fi headphones and DACs",
        },
        format="json",
    )
    assert apply_a.status_code == 201
    store_a_id = apply_a.json()["id"]
    assert apply_a.json()["slug"] == "bangkok-audio-lab"
    assert apply_a.json()["status"] == "pending"

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login_token(client, 'seller_b@dvm.local')}")
    apply_b = client.post(
        "/api/v1/vendors/apply/",
        {"store_name": "Chiang Mai Craft Coffee"},
        format="json",
    )
    assert apply_b.status_code == 201
    store_b_id = apply_b.json()["id"]

    # 2. Admin approves both stores (promoting both owners to SELLER atomically) & creates category
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login_token(client, 'admin@dvm.local')}")
    for sid in (store_a_id, store_b_id):
        rev = client.post(
            f"/api/v1/vendors/admin/stores/{sid}/review/",
            {"action": "approve"},
            format="json",
        )
        assert rev.status_code == 200
        assert rev.json()["status"] == "approved"

    cat_res = client.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Audio & Electronics", "description": "Headphones, speakers & DACs"},
        format="json",
    )
    assert cat_res.status_code == 201
    category_id = cat_res.json()["id"]

    # 3. Seller A re-logs in (now role=seller) and creates multi-SKU JSONB product
    seller_a_token = _login_token(client, "seller_a@dvm.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_a_token}")
    me_a = client.get("/api/v1/auth/me/")
    assert me_a.json()["role"] == "seller"

    prod_res = client.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": category_id,
            "name": "Studio Planar Headphones X1",
            "description": "Open-back planar magnetic headphones",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "planar-x1-blk",
                    "price_satang": 1_290_000,
                    "initial_stock": 8,
                    "attributes": {"color": "Matte Black", "cable": "3.5mm"},
                },
                {
                    "sku_code": "planar-x1-slv-bal",
                    "price_satang": 1_450_000,
                    "initial_stock": 4,
                    "attributes": {"color": "Silver", "cable": "4.4mm Balanced"},
                },
            ],
        },
        format="json",
    )
    assert prod_res.status_code == 201
    product_data = prod_res.json()
    product_a_id = product_data["id"]
    sku_1_id = product_data["skus"][0]["id"]
    assert product_data["min_price_satang"] == 1_290_000
    assert product_data["skus"][0]["sku_code"] == "PLANAR-X1-BLK"
    assert product_data["skus"][0]["available_qty"] == 8

    # Create a second product so N+1 query count assertion tests multi-row batching
    second_prod = client.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": category_id,
            "name": "Desktop USB-C DAC Amp Pro",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "dac-pro-usb",
                    "price_satang": 590_000,
                    "initial_stock": 15,
                    "attributes": {"edition": "Standard"},
                }
            ],
        },
        format="json",
    )
    assert second_prod.status_code == 201

    # 4. Public storefront search & detail (assert fixed 5 SQL queries — zero N+1!)
    client.credentials()
    # Constant O(1) queries regardless of product count:
    # count, products+category, skus prefetch, images prefetch, vendors batch, inventory batch
    with django_assert_num_queries(6):  # type: ignore[operator]
        list_res = client.get(
            "/api/v1/catalog/products/?category=audio-electronics&ordering=price_asc"
        )
    assert list_res.status_code == 200
    list_body = list_res.json()
    assert list_body["total_count"] == 2
    assert list_body["items"][0]["name"] == "Desktop USB-C DAC Amp Pro"
    assert list_body["items"][1]["total_available_qty"] == 12
    assert list_body["items"][1]["store_name"] == "Bangkok Audio Lab"

    detail_res = client.get("/api/v1/catalog/products/studio-planar-headphones-x1/")
    assert detail_res.status_code == 200
    assert len(detail_res.json()["skus"]) == 2

    # 5. Inventory restock (+5), negative adjustment (-3), overflow rejection (409), & ledger check
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_a_token}")
    restock_res = client.post(
        f"/api/v1/inventory/seller/skus/{sku_1_id}/adjust/",
        {"delta_qty": 5, "reason": "Supplier shipment PO-101"},
        format="json",
    )
    assert restock_res.status_code == 200
    assert restock_res.json()["available_qty"] == 13

    overflow_res = client.post(
        f"/api/v1/inventory/seller/skus/{sku_1_id}/adjust/",
        {"delta_qty": -20, "reason": "Attempt invalid negative"},
        format="json",
    )
    assert overflow_res.status_code == 409
    assert overflow_res.json()["error"]["code"] == "insufficient_stock"

    ledger_res = client.get(f"/api/v1/inventory/seller/skus/{sku_1_id}/movements/")
    assert ledger_res.status_code == 200
    movements = ledger_res.json()
    assert len(movements) == 2
    assert movements[0]["movement_type"] == "restock"
    assert movements[0]["balance_after"] == 13
    assert movements[1]["movement_type"] == "initial"
    assert movements[1]["balance_after"] == 8

    # 6. Tenant Isolation: Seller B probing Seller A's product or SKU stock gets 404 (no leak)
    seller_b_token = _login_token(client, "seller_b@dvm.local")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {seller_b_token}")

    cross_prod = client.patch(
        f"/api/v1/catalog/seller/products/{product_a_id}/status/",
        {"status": "archived"},
        format="json",
    )
    assert cross_prod.status_code == 404

    cross_stock = client.post(
        f"/api/v1/inventory/seller/skus/{sku_1_id}/adjust/",
        {"delta_qty": 1, "reason": "Cross-tenant probe"},
        format="json",
    )
    assert cross_stock.status_code == 404

    cross_ledger = client.get(f"/api/v1/inventory/seller/skus/{sku_1_id}/movements/")
    assert cross_ledger.status_code == 404
