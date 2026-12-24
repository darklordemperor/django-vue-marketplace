"""Application commands and output DTOs for vendor stores."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.vendors.domain.entities import VendorStore
from apps.vendors.domain.value_objects import VendorReviewAction, VendorStatus


@dataclass(frozen=True, slots=True)
class ApplyForVendorCommand:
    """Command to apply for a new vendor storefront."""

    owner_user_id: UUID
    store_name: str
    slug: str | None
    description: str


@dataclass(frozen=True, slots=True)
class ReviewVendorStoreCommand:
    """Admin moderation command to approve or suspend a vendor store."""

    store_id: UUID
    action: VendorReviewAction
    reason: str = ""


@dataclass(frozen=True, slots=True)
class VendorStoreResult:
    """Read-only VendorStore DTO returned across module boundaries and presentation."""

    id: UUID
    owner_user_id: UUID
    store_name: str
    slug: str
    description: str
    status: VendorStatus
    rejection_reason: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: VendorStore) -> VendorStoreResult:
        """Convert pure VendorStore entity to application DTO."""
        return cls(
            id=entity.id,
            owner_user_id=entity.owner_user_id,
            store_name=entity.store_name,
            slug=entity.slug,
            description=entity.description,
            status=entity.status,
            rejection_reason=entity.rejection_reason,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class PublicVendorStoreResult:
    """Public storefront projection for GET /api/v1/vendors/stores/<slug>/."""

    id: UUID
    store_name: str
    slug: str
    description: str
    active_product_count: int
    created_at: datetime
