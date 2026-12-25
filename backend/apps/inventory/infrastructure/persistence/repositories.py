"""PostgreSQL 18 Django ORM implementation of InventoryRepository."""

from datetime import datetime
from uuid import UUID

from django.db import models

from apps.inventory.domain.entities import StockItem, StockMovement, StockReservation
from apps.inventory.domain.exceptions import StockItemNotFoundError
from apps.inventory.domain.repositories import (
    BulkStockProvisionSpec,
    StockLineRequest,
    StoreStockSummary,
)
from apps.inventory.domain.value_objects import ReservationStatus, StockMovementType
from apps.inventory.infrastructure.persistence.mappers import InventoryMapper
from apps.inventory.infrastructure.persistence.models import (
    StockItemModel,
    StockMovementModel,
    StockReservationModel,
)


class DjangoInventoryRepository:
    """Concrete InventoryRepository using PostgreSQL 18 row locks and ledger inserts."""

    def provision_stock(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
        sku_code: str,
        product_name: str,
        initial_qty: int,
        actor_user_id: UUID,
    ) -> StockItem:
        record = StockItemModel.objects.create(
            sku_id=sku_id,
            store_id=store_id,
            sku_code=sku_code,
            product_name=product_name,
            available_qty=initial_qty,
            reserved_qty=0,
        )
        if initial_qty > 0:
            StockMovementModel.objects.create(
                stock_item=record,
                sku_id=sku_id,
                store_id=store_id,
                movement_type=StockMovementType.INITIAL.value,
                delta_qty=initial_qty,
                balance_after=initial_qty,
                reason="Initial SKU stock provisioning",
                actor_user_id=actor_user_id,
            )
        return InventoryMapper.stock_to_domain(record)

    def rename_items(self, sku_ids: set[UUID], product_name: str) -> None:
        # Locked in the same order as checkout locks them, so the two can't block each other
        locked = StockItemModel.objects.select_for_update().filter(sku_id__in=sku_ids)
        ids = [item.id for item in locked.order_by("sku_id")]
        StockItemModel.objects.filter(id__in=ids).update(product_name=product_name)

    def get_by_sku_id(self, sku_id: UUID) -> StockItem | None:
        record = StockItemModel.objects.filter(sku_id=sku_id).first()
        return InventoryMapper.stock_to_domain(record) if record is not None else None

    def get_for_update_by_sku(self, sku_id: UUID) -> StockItem | None:
        record = StockItemModel.objects.select_for_update().filter(sku_id=sku_id).first()
        return InventoryMapper.stock_to_domain(record) if record is not None else None

    def get_available_map_by_sku_ids(self, sku_ids: set[UUID]) -> dict[UUID, int]:
        rows = StockItemModel.objects.filter(sku_id__in=sku_ids).values_list(
            "sku_id", "available_qty"
        )
        return {sku_id: int(qty) for sku_id, qty in rows}

    def list_by_store(self, store_id: UUID) -> tuple[StockItem, ...]:
        qs = StockItemModel.objects.filter(store_id=store_id).order_by("product_name", "sku_code")
        return tuple(InventoryMapper.stock_to_domain(rec) for rec in qs)

    def save_adjustment(
        self,
        *,
        stock_item: StockItem,
        movement_type: StockMovementType,
        delta_qty: int,
        reason: str,
        actor_user_id: UUID,
    ) -> tuple[StockItem, StockMovement]:
        record = StockItemModel.objects.filter(id=stock_item.id).first()
        if record is None:
            raise StockItemNotFoundError()

        record.available_qty = stock_item.available_qty
        record.reserved_qty = stock_item.reserved_qty
        record.save(update_fields=["available_qty", "reserved_qty", "updated_at"])

        movement_rec = StockMovementModel.objects.create(
            stock_item=record,
            sku_id=record.sku_id,
            store_id=record.store_id,
            movement_type=movement_type.value,
            delta_qty=delta_qty,
            balance_after=record.available_qty,
            reason=reason,
            actor_user_id=actor_user_id,
        )
        return (
            InventoryMapper.stock_to_domain(record),
            InventoryMapper.movement_to_domain(movement_rec),
        )

    def list_movements_for_sku(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
    ) -> tuple[StockMovement, ...]:
        qs = StockMovementModel.objects.filter(sku_id=sku_id, store_id=store_id).order_by(
            "-created_at"
        )
        return tuple(InventoryMapper.movement_to_domain(rec) for rec in qs)

    def reserve_order_lines(
        self,
        *,
        order_id: UUID,
        lines: tuple[StockLineRequest, ...],
        expires_at: datetime,
        actor_user_id: UUID,
    ) -> tuple[StockReservation, ...]:
        """Lock StockItem rows in deterministic sorted sku_id order to prevent deadlocks."""
        sorted_lines = sorted(lines, key=lambda item: str(item.sku_id))
        sku_ids = [line.sku_id for line in sorted_lines]
        locked_records = {
            rec.sku_id: rec
            for rec in StockItemModel.objects.select_for_update()
            .filter(sku_id__in=sku_ids)
            .order_by("sku_id")
        }

        created_reservations: list[StockReservation] = []
        for line in sorted_lines:
            rec = locked_records.get(line.sku_id)
            if rec is None:
                raise StockItemNotFoundError()
            updated_entity = InventoryMapper.stock_to_domain(rec).reserve_for_checkout(
                line.quantity
            )
            rec.available_qty = updated_entity.available_qty
            rec.reserved_qty = updated_entity.reserved_qty
            rec.save(update_fields=["available_qty", "reserved_qty", "updated_at"])

            res_rec = StockReservationModel.objects.create(
                order_id=order_id,
                stock_item=rec,
                sku_id=rec.sku_id,
                store_id=rec.store_id,
                quantity=line.quantity,
                status=ReservationStatus.ACTIVE.value,
                expires_at=expires_at,
            )
            StockMovementModel.objects.create(
                stock_item=rec,
                sku_id=rec.sku_id,
                store_id=rec.store_id,
                movement_type=StockMovementType.RESERVE.value,
                delta_qty=-line.quantity,
                balance_after=rec.available_qty,
                reason=f"Reserved for order {order_id}",
                actor_user_id=actor_user_id,
            )
            created_reservations.append(InventoryMapper.reservation_to_domain(res_rec))

        return tuple(created_reservations)

    def commit_order_reservations(self, *, order_id: UUID) -> None:
        active_res = list(
            StockReservationModel.objects.select_for_update()
            .filter(order_id=order_id, status=ReservationStatus.ACTIVE.value)
            .order_by("sku_id")
        )
        if not active_res:
            return
        locked_items = {
            rec.id: rec
            for rec in StockItemModel.objects.select_for_update()
            .filter(id__in=[r.stock_item_id for r in active_res])
            .order_by("sku_id")
        }
        for res in active_res:
            item_rec = locked_items[res.stock_item_id]
            updated = InventoryMapper.stock_to_domain(item_rec).commit_reservation(res.quantity)
            item_rec.reserved_qty = updated.reserved_qty
            item_rec.save(update_fields=["reserved_qty", "updated_at"])
            res.status = ReservationStatus.COMMITTED.value
            res.save(update_fields=["status", "updated_at"])

    def release_order_reservations(
        self,
        *,
        order_id: UUID,
        actor_user_id: UUID,
        reason: str,
        sku_ids: set[UUID] | None = None,
    ) -> None:
        qs = StockReservationModel.objects.select_for_update().filter(
            order_id=order_id,
            status=ReservationStatus.ACTIVE.value,
        )
        if sku_ids is not None:
            qs = qs.filter(sku_id__in=sku_ids)
        active_res = list(qs.order_by("sku_id"))
        if not active_res:
            return
        locked_items = {
            rec.id: rec
            for rec in StockItemModel.objects.select_for_update()
            .filter(id__in=[r.stock_item_id for r in active_res])
            .order_by("sku_id")
        }
        for res in active_res:
            item_rec = locked_items[res.stock_item_id]
            updated = InventoryMapper.stock_to_domain(item_rec).release_reservation(res.quantity)
            item_rec.available_qty = updated.available_qty
            item_rec.reserved_qty = updated.reserved_qty
            item_rec.save(update_fields=["available_qty", "reserved_qty", "updated_at"])

            res.status = ReservationStatus.RELEASED.value
            res.save(update_fields=["status", "updated_at"])

            StockMovementModel.objects.create(
                stock_item=item_rec,
                sku_id=item_rec.sku_id,
                store_id=item_rec.store_id,
                movement_type=StockMovementType.RELEASE.value,
                delta_qty=res.quantity,
                balance_after=item_rec.available_qty,
                reason=reason,
                actor_user_id=actor_user_id,
            )

    def restock_refunded_lines(
        self,
        *,
        lines: tuple[StockLineRequest, ...],
        actor_user_id: UUID,
        reason: str,
    ) -> None:
        sorted_lines = sorted(lines, key=lambda item: str(item.sku_id))
        locked_items = {
            rec.sku_id: rec
            for rec in StockItemModel.objects.select_for_update()
            .filter(sku_id__in=[line.sku_id for line in sorted_lines])
            .order_by("sku_id")
        }
        for line in sorted_lines:
            item_rec = locked_items.get(line.sku_id)
            if item_rec is None:
                continue
            updated = InventoryMapper.stock_to_domain(item_rec).restock_refund(line.quantity)
            item_rec.available_qty = updated.available_qty
            item_rec.save(update_fields=["available_qty", "updated_at"])
            StockMovementModel.objects.create(
                stock_item=item_rec,
                sku_id=item_rec.sku_id,
                store_id=item_rec.store_id,
                movement_type=StockMovementType.RELEASE.value,
                delta_qty=line.quantity,
                balance_after=item_rec.available_qty,
                reason=reason,
                actor_user_id=actor_user_id,
            )

    def get_store_stock_summary(self, store_id: UUID) -> StoreStockSummary:
        agg = StockItemModel.objects.filter(store_id=store_id).aggregate(
            total_skus=models.Count("id"),
            total_available=models.Sum("available_qty"),
            total_reserved=models.Sum("reserved_qty"),
            out_of_stock=models.Count("id", filter=models.Q(available_qty=0)),
            low_stock=models.Count(
                "id",
                filter=models.Q(available_qty__gt=0, available_qty__lte=3),
            ),
        )
        return StoreStockSummary(
            total_skus=int(agg["total_skus"] or 0),
            total_available_units=int(agg["total_available"] or 0),
            total_reserved_units=int(agg["total_reserved"] or 0),
            low_stock_skus_count=int(agg["low_stock"] or 0),
            out_of_stock_skus_count=int(agg["out_of_stock"] or 0),
        )

    def bulk_provision_stock(
        self,
        specs: tuple[BulkStockProvisionSpec, ...],
    ) -> int:
        if not specs:
            return 0
        stock_models = [
            StockItemModel(
                sku_id=s.sku_id,
                store_id=s.store_id,
                sku_code=s.sku_code,
                product_name=s.product_name,
                available_qty=s.initial_qty,
                reserved_qty=0,
            )
            for s in specs
        ]
        created_items = StockItemModel.objects.bulk_create(stock_models, batch_size=500)
        item_by_sku = {rec.sku_id: rec for rec in created_items}

        movements = [
            StockMovementModel(
                stock_item=item_by_sku[s.sku_id],
                sku_id=s.sku_id,
                store_id=s.store_id,
                movement_type=StockMovementType.INITIAL.value,
                delta_qty=s.initial_qty,
                balance_after=s.initial_qty,
                reason="Initial bulk SKU stock provisioning",
                actor_user_id=s.actor_user_id,
            )
            for s in specs
            if s.initial_qty > 0
        ]
        if movements:
            StockMovementModel.objects.bulk_create(movements, batch_size=500)
        return len(created_items)
