"""Domain repository contract for inventory stock items and movements."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from apps.inventory.domain.entities import StockItem, StockMovement
from apps.inventory.domain.value_objects import StockMovementType


@dataclass(frozen=True, slots=True)
class StockLineRequest:
    """SKU quantity tuple used in batch reservation and refund restock operations."""

    sku_id: UUID
    quantity: int


@dataclass(frozen=True, slots=True)
class StoreStockSummary:
    """Aggregated stock health metrics for a single vendor store."""

    total_skus: int
    total_available_units: int
    total_reserved_units: int
    low_stock_skus_count: int
    out_of_stock_skus_count: int


@dataclass(frozen=True, slots=True)
class BulkStockProvisionSpec:
    """Single SKU stock initialization spec for high-throughput batch seeding."""

    sku_id: UUID
    store_id: UUID
    sku_code: str
    product_name: str
    initial_qty: int
    actor_user_id: UUID


class InventoryRepository(Protocol):
    """Persistence contract for StockItem aggregates and StockMovement ledger."""

    def provision_stock(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
        sku_code: str,
        product_name: str,
        initial_qty: int,
        actor_user_id: UUID,
    ) -> StockItem: ...

    def get_by_sku_id(self, sku_id: UUID) -> StockItem | None: ...

    def get_for_update_by_sku(self, sku_id: UUID) -> StockItem | None: ...

    def get_available_map_by_sku_ids(self, sku_ids: set[UUID]) -> dict[UUID, int]: ...

    def list_by_store(self, store_id: UUID) -> tuple[StockItem, ...]: ...

    def save_adjustment(
        self,
        *,
        stock_item: StockItem,
        movement_type: StockMovementType,
        delta_qty: int,
        reason: str,
        actor_user_id: UUID,
    ) -> tuple[StockItem, StockMovement]: ...

    def list_movements_for_sku(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
    ) -> tuple[StockMovement, ...]: ...

    def reserve_order_lines(
        self,
        *,
        order_id: UUID,
        lines: tuple[StockLineRequest, ...],
        expires_at: datetime,
        actor_user_id: UUID,
    ) -> tuple[StockItem, ...]:
        """Returns each SKU's stock as it is after the reservation."""
        ...

    def commit_order_reservations(self, *, order_id: UUID) -> None: ...

    def release_order_reservations(
        self,
        *,
        order_id: UUID,
        actor_user_id: UUID,
        reason: str,
        sku_ids: set[UUID] | None = None,
    ) -> None: ...

    def restock_refunded_lines(
        self,
        *,
        lines: tuple[StockLineRequest, ...],
        actor_user_id: UUID,
        reason: str,
    ) -> None: ...

    def get_store_stock_summary(self, store_id: UUID) -> StoreStockSummary: ...

    def rename_items(self, sku_ids: set[UUID], product_name: str) -> None: ...

    def bulk_provision_stock(
        self,
        specs: tuple[BulkStockProvisionSpec, ...],
    ) -> int: ...
