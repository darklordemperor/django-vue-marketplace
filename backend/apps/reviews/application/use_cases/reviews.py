"""Use cases for creating and listing verified buyer product reviews."""

from uuid import UUID

from apps.reviews.application.dto import (
    CreateProductReviewCommand,
    ProductReviewResult,
    ProductReviewsOverviewResult,
)
from apps.reviews.application.ports import (
    ReviewBuyerNamePort,
    ReviewPurchaseVerificationPort,
)
from apps.reviews.domain.exceptions import DuplicateReviewError, ReviewNotEligibleError
from apps.reviews.domain.repositories import ReviewRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class CreateProductReviewUseCase:
    """Creates a verified 1..5 star review strictly for buyers with a delivered purchase."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        review_repo: ReviewRepository,
        purchase_port: ReviewPurchaseVerificationPort,
        buyer_name_port: ReviewBuyerNamePort,
    ) -> None:
        self._uow = uow
        self._review_repo = review_repo
        self._purchase_port = purchase_port
        self._buyer_name_port = buyer_name_port

    def execute(self, cmd: CreateProductReviewCommand) -> ProductReviewResult:
        if cmd.rating < 1 or cmd.rating > 5:
            raise ValidationDomainError("Rating must be an integer between 1 and 5.")
        cleaned_title = cmd.title.strip()
        cleaned_comment = cmd.comment.strip()
        if len(cleaned_title) < 2 or len(cleaned_title) > 140:
            raise ValidationDomainError("Review title must be 2-140 characters.")
        if len(cleaned_comment) < 5 or len(cleaned_comment) > 2000:
            raise ValidationDomainError("Review comment must be 5-2000 characters.")

        sub_order_id = self._purchase_port.find_delivered_sub_order_for_product(
            buyer_user_id=cmd.buyer_user_id,
            product_id=cmd.product_id,
        )
        if sub_order_id is None:
            raise ReviewNotEligibleError()

        with self._uow:
            if self._review_repo.exists_for_buyer_and_product(
                buyer_user_id=cmd.buyer_user_id,
                product_id=cmd.product_id,
            ):
                raise DuplicateReviewError()
            created = self._review_repo.create_review(
                product_id=cmd.product_id,
                buyer_user_id=cmd.buyer_user_id,
                sub_order_id=sub_order_id,
                rating=cmd.rating,
                title=cleaned_title,
                comment=cleaned_comment,
            )

        names = self._buyer_name_port.get_display_names({created.buyer_user_id})
        return ProductReviewResult(
            id=created.id,
            product_id=created.product_id,
            buyer_user_id=created.buyer_user_id,
            buyer_name=names.get(created.buyer_user_id, "Verified Buyer"),
            sub_order_id=created.sub_order_id,
            rating=created.rating,
            title=created.title,
            comment=created.comment,
            created_at=created.created_at,
        )


class ListProductReviewsQuery:
    """Public query returning aggregated rating stats and verified buyer reviews."""

    def __init__(
        self,
        *,
        review_repo: ReviewRepository,
        buyer_name_port: ReviewBuyerNamePort,
    ) -> None:
        self._review_repo = review_repo
        self._buyer_name_port = buyer_name_port

    def execute(self, product_id: UUID) -> ProductReviewsOverviewResult:
        summary = self._review_repo.get_summary_for_product(product_id)
        rows = self._review_repo.list_for_product(product_id)
        names = self._buyer_name_port.get_display_names({r.buyer_user_id for r in rows})
        return ProductReviewsOverviewResult(
            product_id=product_id,
            average_rating=summary.average_rating,
            review_count=summary.review_count,
            reviews=tuple(
                ProductReviewResult(
                    id=r.id,
                    product_id=r.product_id,
                    buyer_user_id=r.buyer_user_id,
                    buyer_name=names.get(r.buyer_user_id, "Verified Buyer"),
                    sub_order_id=r.sub_order_id,
                    rating=r.rating,
                    title=r.title,
                    comment=r.comment,
                    created_at=r.created_at,
                )
                for r in rows
            ),
        )
