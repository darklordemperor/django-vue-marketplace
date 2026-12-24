"""Domain exceptions for vendor stores."""

from shared_kernel.domain.exceptions import (
    ConflictDomainError,
    NotFoundDomainError,
    PermissionDeniedDomainError,
    ValidationDomainError,
)


class VendorStoreAlreadyExistsError(ConflictDomainError):
    """Raised when an owner already has a store or slug is taken."""

    code = "vendor_store_already_exists"


class VendorStoreNotFoundError(NotFoundDomainError):
    """Raised when a vendor store cannot be located."""

    code = "vendor_store_not_found"

    def __init__(self) -> None:
        super().__init__("Vendor store not found.")


class VendorStoreNotApprovedError(PermissionDeniedDomainError):
    """Raised when a non-approved vendor attempts seller operations."""

    code = "vendor_store_not_approved"

    def __init__(self, status: str) -> None:
        super().__init__(
            f"Vendor store is currently '{status}' and cannot publish or mutate catalog.",
            details={"status": status},
        )


class InvalidVendorTransitionError(ValidationDomainError):
    """Raised when a store transition violates state machine rules."""

    code = "invalid_vendor_transition"
