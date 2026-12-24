"""PostgreSQL 18 Django ORM implementation of ReviewRepository."""

from uuid import UUID

from django.db import IntegrityError, models

from apps.reviews.domain.entities import ProductRatingSummary, ProductReview
from apps.reviews.domain.exceptions import DuplicateReviewError
from apps.reviews.infrastructure.persistence.models import ProductReviewModel


class DjangoReviewRepository:
    """Concrete ReviewRepository backed by PostgreSQL 18."""

    @staticmethod
    def _to_domain(rec: ProductReviewModel) -> ProductReview:
        return ProductReview(
            id=rec.id,
            product_id=rec.product_id,
            buyer_user_id=rec.buyer_user_id,
            sub_order_id=rec.sub_order_id,
            rating=int(rec.rating),
            title=rec.title,
            comment=rec.comment,
            created_at=rec.created_at,
        )

    def exists_for_buyer_and_product(self, *, buyer_user_id: UUID, product_id: UUID) -> bool:
        return bool(
            ProductReviewModel.objects.filter(
                buyer_user_id=buyer_user_id,
                product_id=product_id,
            ).exists()
        )

    def create_review(
        self,
        *,
        product_id: UUID,
        buyer_user_id: UUID,
        sub_order_id: UUID,
        rating: int,
        title: str,
        comment: str,
    ) -> ProductReview:
        try:
            rec = ProductReviewModel.objects.create(
                product_id=product_id,
                buyer_user_id=buyer_user_id,
                sub_order_id=sub_order_id,
                rating=rating,
                title=title,
                comment=comment,
            )
        except IntegrityError as exc:
            raise DuplicateReviewError() from exc
        return self._to_domain(rec)

    def list_for_product(self, product_id: UUID) -> tuple[ProductReview, ...]:
        qs = ProductReviewModel.objects.filter(product_id=product_id).order_by("-created_at")
        return tuple(self._to_domain(r) for r in qs)

    def get_summary_for_product(self, product_id: UUID) -> ProductRatingSummary:
        agg = ProductReviewModel.objects.filter(product_id=product_id).aggregate(
            avg_rating=models.Avg("rating"),
            count=models.Count("id"),
        )
        return ProductRatingSummary(
            product_id=product_id,
            average_rating=round(float(agg["avg_rating"] or 0.0), 2),
            review_count=int(agg["count"] or 0),
        )
