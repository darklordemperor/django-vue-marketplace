"""Pure domain entities for verified buyer product reviews."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ProductReview:
    """Verified buyer review tied to a delivered SellerSubOrder."""

    id: UUID
    product_id: UUID
    buyer_user_id: UUID
    sub_order_id: UUID
    rating: int
    title: str
    comment: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProductRatingSummary:
    """Aggregated star rating summary for a product."""

    product_id: UUID
    average_rating: float
    review_count: int
