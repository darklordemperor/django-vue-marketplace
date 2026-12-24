"""Use case: Initialize stock balance when a new SKU is created."""

from apps.inventory.application.dto import ProvisionStockCommand, StockItemResult
from apps.inventory.domain.repositories import BulkStockProvisionSpec, InventoryRepository
from shared_kernel.domain.exceptions import ValidationDomainError


class ProvisionInitialStockUseCase:
    """Creates a StockItem (and INITIAL ledger entry when initial_qty > 0)."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(self, cmd: ProvisionStockCommand) -> StockItemResult:
        if cmd.initial_qty < 0:
            raise ValidationDomainError("Initial stock quantity cannot be negative.")
        item = self._inventory_repo.provision_stock(
            sku_id=cmd.sku_id,
            store_id=cmd.store_id,
            sku_code=cmd.sku_code,
            product_name=cmd.product_name,
            initial_qty=cmd.initial_qty,
            actor_user_id=cmd.actor_user_id,
        )
        return StockItemResult.from_entity(item)


class BulkProvisionStockUseCase:
    """Batch-provisions initial stock rows and INITIAL ledger records in bulk."""

    def __init__(self, *, inventory_repo: InventoryRepository) -> None:
        self._inventory_repo = inventory_repo

    def execute(self, specs: tuple[BulkStockProvisionSpec, ...]) -> int:
        for spec in specs:
            if spec.initial_qty < 0:
                raise ValidationDomainError("Initial stock quantity cannot be negative.")
        return self._inventory_repo.bulk_provision_stock(specs)
