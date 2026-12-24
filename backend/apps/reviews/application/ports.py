"""Outbound ports for verified purchase checks and buyer display names."""

from typing import Protocol
from uuid import UUID


class ReviewPurchaseVerificationPort(Protocol):
    """Verifies whether a buyer has a DELIVERED sub-order containing a product."""

    def find_delivered_sub_order_for_product(
        self,
        *,
        buyer_user_id: UUID,
        product_id: UUID,
    ) -> UUID | None: ...


class ReviewBuyerNamePort(Protocol):
    """Batched lookup returning buyer display names for review cards."""

    def get_display_names(self, user_ids: set[UUID]) -> dict[UUID, str]: ...
