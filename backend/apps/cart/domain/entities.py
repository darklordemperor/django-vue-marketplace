"""Pure domain entities for buyer shopping carts."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CartItem:
    """Single SKU line inside a buyer's cart."""

    id: UUID
    sku_id: UUID
    quantity: int


@dataclass(frozen=True, slots=True)
class Cart:
    """Storage-neutral Cart aggregate root."""

    id: UUID
    user_id: UUID
    items: tuple[CartItem, ...]
    updated_at: datetime

    def quantity_map(self) -> dict[UUID, int]:
        """Return {sku_id: quantity} mapping for fast merge math."""
        return {item.sku_id: item.quantity for item in self.items}
