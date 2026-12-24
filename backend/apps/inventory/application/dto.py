"""Application commands and output DTOs for inventory."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.inventory.domain.entities import StockItem, StockMovement
from apps.inventory.domain.value_objects import StockMovementType


@dataclass(frozen=True, slots=True)
class ProvisionStockCommand:
    """Internal cross-module command to initialize a SKU's stock balance."""

    sku_id: UUID
    store_id: UUID
    sku_code: str
    product_name: str
    initial_qty: int
    actor_user_id: UUID


@dataclass(frozen=True, slots=True)
class AdjustSellerStockCommand:
    """Seller command to restock (+delta) or manually adjust (-delta) a SKU."""

    actor_user_id: UUID
    sku_id: UUID
    delta_qty: int
    reason: str


@dataclass(frozen=True, slots=True)
class StockItemResult:
    """Read-only stock balance representation."""

    id: UUID
    sku_id: UUID
    store_id: UUID
    sku_code: str
    product_name: str
    available_qty: int
    reserved_qty: int
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: StockItem) -> StockItemResult:
        return cls(
            id=entity.id,
            sku_id=entity.sku_id,
            store_id=entity.store_id,
            sku_code=entity.sku_code,
            product_name=entity.product_name,
            available_qty=entity.available_qty,
            reserved_qty=entity.reserved_qty,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class StockMovementResult:
    """Read-only immutable stock movement ledger entry."""

    id: UUID
    stock_item_id: UUID
    sku_id: UUID
    store_id: UUID
    movement_type: StockMovementType
    delta_qty: int
    balance_after: int
    reason: str
    actor_user_id: UUID
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: StockMovement) -> StockMovementResult:
        return cls(
            id=entity.id,
            stock_item_id=entity.stock_item_id,
            sku_id=entity.sku_id,
            store_id=entity.store_id,
            movement_type=entity.movement_type,
            delta_qty=entity.delta_qty,
            balance_after=entity.balance_after,
            reason=entity.reason,
            actor_user_id=entity.actor_user_id,
            created_at=entity.created_at,
        )
