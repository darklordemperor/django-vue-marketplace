"""Outbound cross-module ports required by inventory use cases."""

from typing import Protocol
from uuid import UUID


class VendorOwnershipPort(Protocol):
    """Port resolving an authenticated seller user ID to their APPROVED store ID."""

    def require_approved_store_id(self, owner_user_id: UUID) -> UUID: ...


class StockRestockAlertPort(Protocol):
    """Port notifying subscribed buyers via outbox when an out-of-stock SKU is restocked."""

    def notify_back_in_stock(
        self,
        *,
        sku_id: UUID,
        sku_code: str,
        product_name: str,
    ) -> None: ...
