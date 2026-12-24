"""Value objects and enums for vendor stores."""

from enum import StrEnum


class VendorStatus(StrEnum):
    """Lifecycle states of a multi-vendor storefront."""

    PENDING = "pending"
    APPROVED = "approved"
    SUSPENDED = "suspended"


class VendorReviewAction(StrEnum):
    """Admin moderation actions on a vendor store."""

    APPROVE = "approve"
    SUSPEND = "suspend"
