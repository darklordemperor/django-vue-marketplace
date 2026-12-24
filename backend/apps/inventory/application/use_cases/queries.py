"""Read queries for inventory balances and immutable movement ledger."""

from uuid import UUID

from apps.inventory.application.dto import StockItemResult, StockMovementResult
from apps.inventory.application.ports import VendorOwnershipPort
from apps.inventory.domain.exceptions import StockItemNotFoundError
from apps.inventory.domain.repositories import InventoryRepository, StoreStockSummary


class GetAvailableStockMapBySkuIdsQuery:
    """Batched read query returning {sku_id: available_qty} without N+1 queries."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(self, sku_ids: set[UUID]) -> dict[UUID, int]:
        if not sku_ids:
            return {}
        return self._inventory_repo.get_available_map_by_sku_ids(sku_ids)


class ListSellerStockItemsQuery:
    """Lists all stock balances strictly scoped to the caller's approved store."""

    def __init__(
        self,
        *,
        inventory_repo: InventoryRepository,
        vendor_port: VendorOwnershipPort,
    ) -> None:
        self._inventory_repo = inventory_repo
        self._vendor_port = vendor_port

    def execute(self, actor_user_id: UUID) -> tuple[StockItemResult, ...]:
        store_id = self._vendor_port.require_approved_store_id(actor_user_id)
        items = self._inventory_repo.list_by_store(store_id)
        return tuple(StockItemResult.from_entity(i) for i in items)


class ListSellerSkuMovementsQuery:
    """Lists movement ledger entries for a SKU owned by the caller's store."""

    def __init__(
        self,
        *,
        inventory_repo: InventoryRepository,
        vendor_port: VendorOwnershipPort,
    ) -> None:
        self._inventory_repo = inventory_repo
        self._vendor_port = vendor_port

    def execute(self, *, actor_user_id: UUID, sku_id: UUID) -> tuple[StockMovementResult, ...]:
        store_id = self._vendor_port.require_approved_store_id(actor_user_id)
        stock = self._inventory_repo.get_by_sku_id(sku_id)
        if stock is None:
            raise StockItemNotFoundError()
        stock.ensure_owned_by(store_id)

        movements = self._inventory_repo.list_movements_for_sku(sku_id=sku_id, store_id=store_id)
        return tuple(StockMovementResult.from_entity(m) for m in movements)


class GetStoreStockSummaryQuery:
    """Cross-module read query returning single-query aggregated stock metrics."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(self, store_id: UUID) -> StoreStockSummary:
        return self._inventory_repo.get_store_stock_summary(store_id)
