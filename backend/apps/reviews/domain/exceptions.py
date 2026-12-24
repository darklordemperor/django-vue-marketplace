"""Domain exceptions for product reviews."""

from shared_kernel.domain.exceptions import ConflictDomainError, PermissionDeniedDomainError


class ReviewNotEligibleError(PermissionDeniedDomainError):
    """Raised when a user tries to review a product without a DELIVERED purchase."""

    code = "review_not_eligible"

    def __init__(self) -> None:
        super().__init__(
            "Only buyers with a delivered order containing this product can submit a review."
        )


class DuplicateReviewError(ConflictDomainError):
    """Raised when a buyer submits more than one review for the same product."""

    code = "duplicate_review"

    def __init__(self) -> None:
        super().__init__("You have already reviewed this product.")
