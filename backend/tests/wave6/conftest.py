"""Shared two-store marketplace fixture for the wave 6 order, payment, and account tests."""

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import pytest
from rest_framework.test import APIClient

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import DjangoUserRepository

PASSWORD = "Password123!"
STORES = (("alpha", 100_000, 10), ("beta", 40_000, 10))


def login(email: str) -> APIClient:
    client = APIClient()
    res = client.post(
        "/api/v1/auth/login/", {"email": email, "password": PASSWORD}, format="json"
    )
    assert res.status_code == 200, res.content
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.json()['tokens']['access_token']}")
    return client


@dataclass
class Market:
    """API clients and SKU ids for two approved stores, each selling one product."""

    admin: APIClient
    buyer: APIClient
    sellers: dict[str, APIClient]
    sku_ids: dict[str, str] = field(default_factory=dict)

    def place_order(self, quantities: dict[str, int], **checkout: Any) -> dict[str, Any]:
        res = self.try_place_order(quantities, **checkout)
        assert res.status_code == 201, res.content
        body: dict[str, Any] = res.json()
        return body

    def try_place_order(self, quantities: dict[str, int], **checkout: Any) -> Any:
        for store, quantity in quantities.items():
            added = self.buyer.put(
                "/api/v1/cart/items/",
                {"sku_id": self.sku_ids[store], "quantity": quantity},
                format="json",
            )
            assert added.status_code == 200, added.content
        payload = {
            "recipient_name": "Somchai Buyer",
            "phone": "0891112233",
            "address_line": "123 Rama IX Road",
            "province": "Bangkok",
            "postal_code": "10310",
            "idempotency_key": f"chk-{uuid4().hex}",
            **checkout,
        }
        return self.buyer.post("/api/v1/orders/checkout/", payload, format="json")

    def pay(self, order_id: str) -> dict[str, Any]:
        res = self.buyer.post(
            "/api/v1/payments/checkout/",
            {"order_id": order_id, "idempotency_key": f"pay-{uuid4().hex}"},
            format="json",
        )
        assert res.status_code == 200, res.content
        body: dict[str, Any] = res.json()
        return body

    def cancel_store(self, order: dict[str, Any], store: str) -> dict[str, Any]:
        sub = self.sub_order(order, store)
        res = self.buyer.post(f"/api/v1/orders/{order['id']}/sub-orders/{sub['id']}/cancel/")
        assert res.status_code == 200, res.content
        body: dict[str, Any] = res.json()
        return body

    def ship(self, order: dict[str, Any], store: str, *steps: str) -> None:
        shipment = self.sub_order(order, store)["id"]
        for step in steps:
            res = self.sellers[store].post(
                f"/api/v1/orders/seller/sub-orders/{shipment}/fulfillment/",
                {"target_status": step, "tracking_number": "TH-1"},
                format="json",
            )
            assert res.status_code == 200, res.content

    def buyer_action(
        self, order: dict[str, Any], store: str, action: str, **payload: Any
    ) -> Any:
        """Calls cancel, confirm-receipt or dispute on one shipment."""
        shipment = self.sub_order(order, store)["id"]
        return self.buyer.post(
            f"/api/v1/orders/{order['id']}/sub-orders/{shipment}/{action}/", payload, format="json"
        )

    def wallet(self, store: str) -> dict[str, Any]:
        body: dict[str, Any] = self.sellers[store].get("/api/v1/payouts/seller/wallet/").json()
        return body

    def get_order(self, order_id: str) -> dict[str, Any]:
        body: dict[str, Any] = self.buyer.get(f"/api/v1/orders/{order_id}/").json()
        return body

    def payments(self, order_id: str) -> list[dict[str, Any]]:
        body: list[dict[str, Any]] = self.buyer.get(f"/api/v1/payments/orders/{order_id}/").json()
        return body

    def stock(self, store: str) -> tuple[int, int]:
        item = self.sellers[store].get("/api/v1/inventory/seller/items/").json()[0]
        return item["available_qty"], item["reserved_qty"]

    @staticmethod
    def sub_order(order: dict[str, Any], store: str) -> dict[str, Any]:
        by_store = {s["store_name"]: s for s in order["sub_orders"]}
        sub: dict[str, Any] = by_store[f"{store.title()} Store"]
        return sub


@pytest.fixture
def market(db: None) -> Market:
    repo = DjangoUserRepository()
    for name, role in (
        ("admin", UserRole.ADMIN),
        ("buyer", UserRole.CUSTOMER),
        *((store, UserRole.CUSTOMER) for store, _, _ in STORES),
    ):
        repo.create_user(
            email=f"{name}@w6.local",
            full_name=f"{name.title()} Person",
            raw_password=PASSWORD,
            role=role,
        )

    admin = login("admin@w6.local")
    category_id = admin.post(
        "/api/v1/catalog/admin/categories/", {"name": "Desk Gear"}, format="json"
    ).json()["id"]

    built = Market(admin=admin, buyer=login("buyer@w6.local"), sellers={})
    for store, price_satang, stock in STORES:
        store_id = (
            login(f"{store}@w6.local")
            .post(
                "/api/v1/vendors/apply/", {"store_name": f"{store.title()} Store"}, format="json"
            )
            .json()["id"]
        )
        admin.post(
            f"/api/v1/vendors/admin/stores/{store_id}/review/",
            {"action": "approve"},
            format="json",
        )
        seller = login(f"{store}@w6.local")
        product = seller.post(
            "/api/v1/catalog/seller/products/",
            {
                "category_id": category_id,
                "name": f"{store.title()} Product",
                "publish_immediately": True,
                "skus": [
                    {
                        "sku_code": f"SKU-{store.upper()}",
                        "price_satang": price_satang,
                        "initial_stock": stock,
                        "attributes": {"size": "M"},
                    }
                ],
            },
            format="json",
        )
        assert product.status_code == 201, product.content
        built.sellers[store] = seller
        built.sku_ids[store] = product.json()["skus"][0]["id"]
    return built
