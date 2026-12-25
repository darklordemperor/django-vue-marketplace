"""Domain repository protocol for Cart aggregates."""

from typing import Protocol
from uuid import UUID

from apps.cart.domain.entities import Cart


class CartRepository(Protocol):
    """Persistence contract for buyer carts."""

    def get_or_create_for_user(self, user_id: UUID) -> Cart: ...

    def lock_for_user(self, user_id: UUID) -> None:
        """Make other changes to this cart wait until the current transaction ends."""
        ...

    def upsert_item(self, *, user_id: UUID, sku_id: UUID, quantity: int) -> Cart: ...

    def remove_item(self, *, user_id: UUID, sku_id: UUID) -> Cart: ...

    def replace_items(self, *, user_id: UUID, quantities: dict[UUID, int]) -> Cart: ...

    def clear_cart(self, *, user_id: UUID) -> None: ...
