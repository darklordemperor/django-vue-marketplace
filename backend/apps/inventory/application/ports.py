"""Outbound cross-module ports required by inventory use cases."""

from typing import Protocol
from uuid import UUID

from apps.inventory.domain.entities import StockItem


class VendorOwnershipPort(Protocol):
    """Port resolving an authenticated seller user ID to their APPROVED store ID."""

    def require_approved_store_id(self, owner_user_id: UUID) -> UUID: ...


class LowStockAlertPort(Protocol):
    """Port telling a store's owner that a SKU is running out."""

    def notify_low_stock(self, items: tuple[StockItem, ...]) -> None: ...


class StockRestockAlertPort(Protocol):
    """Port notifying subscribed buyers via outbox when an out-of-stock SKU is restocked."""

    def notify_back_in_stock(
        self,
        *,
        sku_id: UUID,
        sku_code: str,
        product_name: str,
    ) -> None: ...
