"""PostgreSQL 18 ORM model for verified buyer product reviews."""

from django.db import models

from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class ProductReviewModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 product_reviews table with 1..5 rating check and unique buyer/product."""

    product_id = models.UUIDField()
    buyer_user_id = models.UUIDField()
    sub_order_id = models.UUIDField()
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=140)
    comment = models.TextField()

    class Meta:
        db_table = "product_reviews"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["product_id", "created_at"],
                name="idx_reviews_product_created",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["product_id", "buyer_user_id"],
                name="product_reviews_product_buyer_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=5),
                name="product_reviews_rating_range_check",
            ),
        ]

    def __str__(self) -> str:
        return f"Review {self.rating}* on {self.product_id}"
