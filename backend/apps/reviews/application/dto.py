"""Application commands and read DTOs for product reviews."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CreateProductReviewCommand:
    """Buyer command to submit a verified product review."""

    buyer_user_id: UUID
    product_id: UUID
    rating: int
    title: str
    comment: str


@dataclass(frozen=True, slots=True)
class ProductReviewResult:
    """Wire-ready product review item."""

    id: UUID
    product_id: UUID
    buyer_user_id: UUID
    buyer_name: str
    sub_order_id: UUID
    rating: int
    title: str
    comment: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProductReviewsOverviewResult:
    """Aggregated rating stats plus chronological buyer reviews."""

    product_id: UUID
    average_rating: float
    review_count: int
    reviews: tuple[ProductReviewResult, ...]
