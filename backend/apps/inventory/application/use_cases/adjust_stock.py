"""Use case: Seller adjusts or restocks an owned SKU under row-level lock."""

from apps.inventory.application.dto import AdjustSellerStockCommand, StockItemResult
from apps.inventory.application.ports import StockRestockAlertPort, VendorOwnershipPort
from apps.inventory.domain.exceptions import StockItemNotFoundError
from apps.inventory.domain.repositories import InventoryRepository
from apps.inventory.domain.value_objects import StockMovementType
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class AdjustSellerStockUseCase:
    """Locks StockItem row, verifies tenant ownership, updates balance & writes ledger."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        inventory_repo: InventoryRepository,
        vendor_port: VendorOwnershipPort,
        restock_alert_port: StockRestockAlertPort | None = None,
    ) -> None:
        self._uow = uow
        self._inventory_repo = inventory_repo
        self._vendor_port = vendor_port
        self._restock_alert_port = restock_alert_port

    def execute(self, cmd: AdjustSellerStockCommand) -> StockItemResult:
        cleaned_reason = cmd.reason.strip()
        if len(cleaned_reason) < 3:
            raise ValidationDomainError("Stock adjustment reason must be at least 3 characters.")

        store_id = self._vendor_port.require_approved_store_id(cmd.actor_user_id)

        with self._uow:
            current = self._inventory_repo.get_for_update_by_sku(cmd.sku_id)
            if current is None:
                raise StockItemNotFoundError()
            current.ensure_owned_by(store_id)

            adjusted = current.apply_manual_adjustment(cmd.delta_qty)
            movement_type = (
                StockMovementType.RESTOCK
                if cmd.delta_qty > 0
                else StockMovementType.ADJUSTMENT
            )
            saved_item, _ = self._inventory_repo.save_adjustment(
                stock_item=adjusted,
                movement_type=movement_type,
                delta_qty=cmd.delta_qty,
                reason=cleaned_reason,
                actor_user_id=cmd.actor_user_id,
            )
            if (
                current.available_qty == 0
                and saved_item.available_qty > 0
                and self._restock_alert_port is not None
            ):
                self._restock_alert_port.notify_back_in_stock(
                    sku_id=saved_item.sku_id,
                    sku_code=saved_item.sku_code,
                    product_name=saved_item.product_name,
                )

        return StockItemResult.from_entity(saved_item)
