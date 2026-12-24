"""PostgreSQL 18 + DRF end-to-end integration tests for Auth & RBAC."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository


@pytest.mark.django_db
def test_health_check_endpoint_reports_postgres_connected() -> None:
    client = APIClient()
    response = client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


@pytest.mark.django_db
def test_register_login_me_refresh_and_logout_flow() -> None:
    client = APIClient()

    # 1. Register new customer (UUIDv7 PK generated)
    reg_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": "Customer1@Example.com",
            "full_name": "Nattapong Dev",
            "password": "SecurePassword2026!",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    reg_body = reg_res.json()
    assert reg_body["user"]["email"] == "customer1@example.com"
    assert reg_body["user"]["role"] == "customer"
    # Verify UUIDv7 version nibble is '7'
    user_uuid = reg_body["user"]["id"]
    assert user_uuid.split("-")[2].startswith("7")

    # 2. Duplicate registration returns 409 Conflict with clean error envelope
    dup_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": "customer1@example.com",
            "full_name": "Another Name",
            "password": "SecurePassword2026!",
        },
        format="json",
    )
    assert dup_res.status_code == 409
    assert dup_res.json()["error"]["code"] == "email_already_registered"

    # 3. Fetch /me/ using issued access token
    access_token = reg_body["tokens"]["access_token"]
    refresh_token = reg_body["tokens"]["refresh_token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

    me_res = client.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    assert me_res.json()["id"] == user_uuid

    # 4. Rotate refresh token; old refresh token becomes blacklisted
    rot_res = client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": refresh_token},
        format="json",
    )
    assert rot_res.status_code == 200
    new_refresh = rot_res.json()["refresh_token"]
    new_access = rot_res.json()["access_token"]

    reuse_old = client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": refresh_token},
        format="json",
    )
    assert reuse_old.status_code == 401

    # 5. Logout revokes new refresh token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {new_access}")
    logout_res = client.post(
        "/api/v1/auth/logout/",
        {"refresh_token": new_refresh},
        format="json",
    )
    assert logout_res.status_code == 204

    after_logout = client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": new_refresh},
        format="json",
    )
    assert after_logout.status_code == 401


@pytest.mark.django_db
def test_rbac_portal_permissions_isolate_customer_seller_and_admin() -> None:
    repo = DjangoUserRepository()
    repo.create_user(
        email="buyer@shop.local",
        full_name="Buyer User",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    repo.create_user(
        email="seller@shop.local",
        full_name="Seller User",
        raw_password="Password123!",
        role=UserRole.SELLER,
    )
    repo.create_user(
        email="admin@shop.local",
        full_name="Admin User",
        raw_password="Password123!",
        role=UserRole.ADMIN,
    )

    client = APIClient()

    def _login(email: str) -> str:
        res = client.post(
            "/api/v1/auth/login/",
            {"email": email, "password": "Password123!"},
            format="json",
        )
        assert res.status_code == 200
        token: str = res.json()["tokens"]["access_token"]
        return token

    # Buyer denied seller & admin portals
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login('buyer@shop.local')}")
    assert client.get("/api/v1/auth/access/seller/").status_code == 403
    assert client.get("/api/v1/auth/access/admin/").status_code == 403

    # Seller allowed seller portal, denied admin portal
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login('seller@shop.local')}")
    assert client.get("/api/v1/auth/access/seller/").status_code == 200
    assert client.get("/api/v1/auth/access/admin/").status_code == 403

    # Admin allowed admin portal, denied seller-only portal
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {_login('admin@shop.local')}")
    assert client.get("/api/v1/auth/access/admin/").status_code == 200
    assert client.get("/api/v1/auth/access/seller/").status_code == 403
