"""Pure domain entities for StockItem and StockMovement ledger."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.inventory.domain.exceptions import InsufficientStockError, StockItemNotFoundError
from apps.inventory.domain.value_objects import LOW_STOCK_THRESHOLD, StockMovementType
from shared_kernel.domain.exceptions import ValidationDomainError


@dataclass(frozen=True, slots=True)
class StockItem:
    """Storage-neutral stock balance aggregate for a single SKU."""

    id: UUID
    sku_id: UUID
    store_id: UUID
    sku_code: str
    product_name: str
    available_qty: int
    reserved_qty: int
    updated_at: datetime

    def ensure_owned_by(self, store_id: UUID) -> None:
        """Enforce tenant isolation: cross-tenant probes surface as 404 NotFound."""
        if self.store_id != store_id:
            raise StockItemNotFoundError()

    def apply_manual_adjustment(self, delta_qty: int) -> StockItem:
        """Apply a positive restock or negative manual adjustment safely."""
        if delta_qty == 0:
            raise ValidationDomainError("Stock adjustment delta_qty cannot be 0.")
        next_available = self.available_qty + delta_qty
        if next_available < 0:
            raise InsufficientStockError(
                sku_id=self.sku_id,
                requested=abs(delta_qty),
                available=self.available_qty,
            )
        return replace(self, available_qty=next_available)

    def needs_low_stock_alert(self, previous_qty: int) -> bool:
        """True when stock just became low or just ran out, not on every sale after that."""
        became_low = self.available_qty <= LOW_STOCK_THRESHOLD < previous_qty
        ran_out = self.available_qty == 0 < previous_qty
        return became_low or ran_out

    def reserve_for_checkout(self, quantity: int) -> StockItem:
        """Atomically shift sellable stock into reserved_qty for an unpaid order."""
        if quantity <= 0:
            raise ValidationDomainError("Reservation quantity must be positive.")
        if self.available_qty < quantity:
            raise InsufficientStockError(
                sku_id=self.sku_id,
                requested=quantity,
                available=self.available_qty,
            )
        return replace(
            self,
            available_qty=self.available_qty - quantity,
            reserved_qty=self.reserved_qty + quantity,
        )

    def commit_reservation(self, quantity: int) -> StockItem:
        """Finalize reserved stock upon confirmed payment."""
        if quantity <= 0 or self.reserved_qty < quantity:
            raise ValidationDomainError("Cannot commit more stock than currently reserved.")
        return replace(self, reserved_qty=self.reserved_qty - quantity)

    def release_reservation(self, quantity: int) -> StockItem:
        """Return reserved stock back to available_qty on cancellation or expiry."""
        if quantity <= 0 or self.reserved_qty < quantity:
            raise ValidationDomainError("Cannot release more stock than currently reserved.")
        return replace(
            self,
            available_qty=self.available_qty + quantity,
            reserved_qty=self.reserved_qty - quantity,
        )

    def restock_refund(self, quantity: int) -> StockItem:
        """Return refunded order items back into available_qty."""
        if quantity <= 0:
            raise ValidationDomainError("Refund restock quantity must be positive.")
        return replace(self, available_qty=self.available_qty + quantity)


@dataclass(frozen=True, slots=True)
class StockMovement:
    """Immutable append-only audit entry recording every stock balance change."""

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
