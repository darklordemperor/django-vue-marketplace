"""Cross-module use cases for stock reservation, commit, release, and refund restock."""

from collections import Counter
from datetime import datetime
from uuid import UUID

from apps.inventory.application.ports import LowStockAlertPort
from apps.inventory.domain.repositories import InventoryRepository, StockLineRequest


class ReserveOrderStockUseCase:
    """Locks SKU stock items in sorted order and creates TTL reservations."""

    def __init__(
        self, *, inventory_repo: InventoryRepository, low_stock_port: LowStockAlertPort
    ) -> None:
        self._inventory_repo = inventory_repo
        self._low_stock_port = low_stock_port

    def execute(
        self,
        *,
        order_id: UUID,
        lines: tuple[StockLineRequest, ...],
        expires_at: datetime,
        actor_user_id: UUID,
    ) -> None:
        items = self._inventory_repo.reserve_order_lines(
            order_id=order_id,
            lines=lines,
            expires_at=expires_at,
            actor_user_id=actor_user_id,
        )
        taken: Counter[UUID] = Counter()
        for line in lines:
            taken[line.sku_id] += line.quantity
        running_out = tuple(
            item
            for item in items
            if item.needs_low_stock_alert(item.available_qty + taken[item.sku_id])
        )
        if running_out:
            self._low_stock_port.notify_low_stock(running_out)


class CommitOrderStockUseCase:
    """Commits active order reservations once payment succeeds."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(self, *, order_id: UUID) -> None:
        self._inventory_repo.commit_order_reservations(order_id=order_id)


class ReleaseOrderStockUseCase:
    """Releases active order reservations back to available_qty."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(
        self,
        *,
        order_id: UUID,
        actor_user_id: UUID,
        reason: str,
        sku_ids: set[UUID] | None = None,
    ) -> None:
        self._inventory_repo.release_order_reservations(
            order_id=order_id,
            actor_user_id=actor_user_id,
            reason=reason,
            sku_ids=sku_ids,
        )


class RestockRefundedOrderUseCase:
    """Restocks paid items back into available_qty upon refund."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(
        self,
        *,
        lines: tuple[StockLineRequest, ...],
        actor_user_id: UUID,
        reason: str,
    ) -> None:
        self._inventory_repo.restock_refunded_lines(
            lines=lines,
            actor_user_id=actor_user_id,
            reason=reason,
        )
