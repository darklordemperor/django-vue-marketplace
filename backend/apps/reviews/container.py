"""DI container for the reviews bounded context."""

from apps.reviews.application.use_cases.reviews import (
    CreateProductReviewUseCase,
    ListProductReviewsQuery,
)
from apps.reviews.infrastructure.adapters.module_adapters import (
    ReviewBuyerNameAdapter,
    ReviewPurchaseVerificationAdapter,
)
from apps.reviews.infrastructure.persistence.repositories import DjangoReviewRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class ReviewsContainer:
    """Factory wiring adapters into review use cases and queries."""

    @staticmethod
    def create_product_review_use_case() -> CreateProductReviewUseCase:
        return CreateProductReviewUseCase(
            uow=DjangoUnitOfWork(),
            review_repo=DjangoReviewRepository(),
            purchase_port=ReviewPurchaseVerificationAdapter(),
            buyer_name_port=ReviewBuyerNameAdapter(),
        )

    @staticmethod
    def list_product_reviews_query() -> ListProductReviewsQuery:
        return ListProductReviewsQuery(
            review_repo=DjangoReviewRepository(),
            buyer_name_port=ReviewBuyerNameAdapter(),
        )
