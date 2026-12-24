"""ORM <-> Domain Entity mappers for StockItem and StockMovement."""

from apps.inventory.domain.entities import StockItem, StockMovement, StockReservation
from apps.inventory.domain.value_objects import ReservationStatus, StockMovementType
from apps.inventory.infrastructure.persistence.models import (
    StockItemModel,
    StockMovementModel,
    StockReservationModel,
)


class InventoryMapper:
    """Translates inventory ORM models into storage-neutral entities."""

    @staticmethod
    def stock_to_domain(record: StockItemModel) -> StockItem:
        return StockItem(
            id=record.id,
            sku_id=record.sku_id,
            store_id=record.store_id,
            sku_code=record.sku_code,
            product_name=record.product_name,
            available_qty=record.available_qty,
            reserved_qty=record.reserved_qty,
            updated_at=record.updated_at,
        )

    @staticmethod
    def movement_to_domain(record: StockMovementModel) -> StockMovement:
        return StockMovement(
            id=record.id,
            stock_item_id=record.stock_item_id,
            sku_id=record.sku_id,
            store_id=record.store_id,
            movement_type=StockMovementType(record.movement_type),
            delta_qty=record.delta_qty,
            balance_after=record.balance_after,
            reason=record.reason,
            actor_user_id=record.actor_user_id,
            created_at=record.created_at,
        )

    @staticmethod
    def reservation_to_domain(record: StockReservationModel) -> StockReservation:
        return StockReservation(
            id=record.id,
            order_id=record.order_id,
            sku_id=record.sku_id,
            store_id=record.store_id,
            quantity=record.quantity,
            status=ReservationStatus(record.status),
            expires_at=record.expires_at,
            created_at=record.created_at,
        )
