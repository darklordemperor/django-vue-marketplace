"""Domain repository protocol for product reviews."""

from typing import Protocol
from uuid import UUID

from apps.reviews.domain.entities import ProductRatingSummary, ProductReview


class ReviewRepository(Protocol):
    """Persistence contract for ProductReview records."""

    def exists_for_buyer_and_product(self, *, buyer_user_id: UUID, product_id: UUID) -> bool: ...

    def create_review(
        self,
        *,
        product_id: UUID,
        buyer_user_id: UUID,
        sub_order_id: UUID,
        rating: int,
        title: str,
        comment: str,
    ) -> ProductReview: ...

    def list_for_product(self, product_id: UUID) -> tuple[ProductReview, ...]: ...

    def get_summary_for_product(self, product_id: UUID) -> ProductRatingSummary: ...
