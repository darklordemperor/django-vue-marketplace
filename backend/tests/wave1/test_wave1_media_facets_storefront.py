"""Wave 1 integration tests: Media Upload, JSONB Facets, and Public Vendor Storefront."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository

# Minimal valid 1x1 PNG binary (magic bytes + IHDR + IDAT + IEND)
VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _auth_client(email: str, password: str = "Password123!") -> APIClient:
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200
    token = res.json()["tokens"]["access_token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.mark.django_db
def test_wave1_media_upload_jsonb_facets_and_public_vendor_storefront(
    tmp_path: object,
    settings: object,
) -> None:
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    user_repo = DjangoUserRepository()
    user_repo.create_user(
        email="admin_w1@dvm.local",
        full_name="Admin W1",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )
    user_repo.create_user(
        email="seller_w1@dvm.local",
        full_name="Seller W1",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )

    admin = _auth_client("admin_w1@dvm.local")
    seller = _auth_client("seller_w1@dvm.local")

    # Apply + Approve vendor store
    apply_res = seller.post(
        "/api/v1/vendors/apply/",
        {
            "store_name": "Silom Audio Lab",
            "slug": "silom-audio-lab",
            "description": "Studio audio gear",
        },
        format="json",
    )
    assert apply_res.status_code == 201
    store_id = apply_res.json()["id"]

    approve_res = admin.post(
        f"/api/v1/vendors/admin/stores/{store_id}/review/",
        {"action": "approve"},
        format="json",
    )
    assert approve_res.status_code == 200
    # Re-login seller to get refreshed SELLER JWT
    seller = _auth_client("seller_w1@dvm.local")

    # Create category + 2 products with distinct JSONB attributes & prices
    cat_res = admin.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Keyboards", "slug": "keyboards"},
        format="json",
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["id"]

    p1 = seller.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "Apex Linear 75",
            "description": "Custom CNC board",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "W1-LIN-BLK",
                    "price_satang": 490000,
                    "initial_stock": 12,
                    "attributes": {"switch": "Linear", "color": "Matte Black"},
                }
            ],
        },
        format="json",
    )
    assert p1.status_code == 201
    p1_id = p1.json()["id"]
    p1_slug = p1.json()["slug"]

    p2 = seller.post(
        "/api/v1/catalog/seller/products/",
        {
            "category_id": cat_id,
            "name": "Tactile Studio 65",
            "description": "Compact tactile board",
            "publish_immediately": True,
            "skus": [
                {
                    "sku_code": "W1-TAC-SLV",
                    "price_satang": 250000,
                    "initial_stock": 8,
                    "attributes": {"switch": "Tactile", "color": "Silver"},
                }
            ],
        },
        format="json",
    )
    assert p2.status_code == 201

    # --- TASK 1: Product Media Upload & Magic-Byte Validation ---
    bad_file = SimpleUploadedFile("fake.png", b"not-a-real-image", content_type="image/png")
    bad_res = seller.post(
        f"/api/v1/catalog/seller/products/{p1_id}/images/",
        {"image": bad_file, "alt_text": "Spoofed"},
        format="multipart",
    )
    assert bad_res.status_code == 400

    good_file = SimpleUploadedFile("cover.png", VALID_PNG_BYTES, content_type="image/png")
    up_res = seller.post(
        f"/api/v1/catalog/seller/products/{p1_id}/images/",
        {"image": good_file, "alt_text": "Apex front view", "is_primary": True},
        format="multipart",
    )
    assert up_res.status_code == 201
    img_data = up_res.json()
    assert img_data["content_type"] == "image/png"
    assert img_data["is_primary"] is True
    assert img_data["url"].startswith("/media/products/")

    anon = APIClient()
    detail_res = anon.get(f"/api/v1/catalog/products/{p1_slug}/")
    assert detail_res.status_code == 200
    assert len(detail_res.json()["images"]) == 1
    assert detail_res.json()["store_slug"] == "silom-audio-lab"

    # --- TASK 2: JSONB Attribute & Price Facets + Containment Filter ---
    facets_res = anon.get("/api/v1/catalog/facets/?category=keyboards")
    assert facets_res.status_code == 200
    facets_json = facets_res.json()
    assert facets_json["min_price_satang"] == 250000
    assert facets_json["max_price_satang"] == 490000
    attr_map = {a["key"]: a["values"] for a in facets_json["attributes"]}
    assert set(attr_map["switch"]) == {"Linear", "Tactile"}

    filtered_res = anon.get(
        "/api/v1/catalog/products/?attr_switch=Linear&min_price_satang=300000"
    )
    assert filtered_res.status_code == 200
    items = filtered_res.json()["items"]
    assert len(items) == 1
    assert items[0]["slug"] == p1_slug
    assert items[0]["primary_image_url"] == img_data["url"]

    # --- TASK 3: Public Vendor Storefront & store_slug Filter ---
    store_res = anon.get("/api/v1/vendors/stores/silom-audio-lab/")
    assert store_res.status_code == 200
    assert store_res.json()["store_name"] == "Silom Audio Lab"
    assert store_res.json()["active_product_count"] == 2

    store_products_res = anon.get("/api/v1/catalog/products/?store_slug=silom-audio-lab")
    assert store_products_res.status_code == 200
    assert store_products_res.json()["total_count"] == 2

    assert anon.get("/api/v1/vendors/stores/nonexistent-shop/").status_code == 404

    # Delete uploaded image cleanly
    del_res = seller.delete(
        f"/api/v1/catalog/seller/products/{p1_id}/images/{img_data['id']}/"
    )
    assert del_res.status_code == 204
