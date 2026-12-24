"""Pure domain entity for VendorStore."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.vendors.domain.exceptions import (
    InvalidVendorTransitionError,
    VendorStoreNotApprovedError,
)
from apps.vendors.domain.value_objects import VendorStatus


@dataclass(frozen=True, slots=True)
class VendorStore:
    """Storage-neutral VendorStore aggregate root."""

    id: UUID
    owner_user_id: UUID
    store_name: str
    slug: str
    description: str
    status: VendorStatus
    rejection_reason: str
    created_at: datetime
    updated_at: datetime

    def ensure_approved(self) -> None:
        """Guard ensuring only approved storefronts can manage catalog/inventory."""
        if self.status != VendorStatus.APPROVED:
            raise VendorStoreNotApprovedError(self.status.value)

    def approve(self) -> VendorStore:
        """Transition store from PENDING or SUSPENDED to APPROVED."""
        if self.status == VendorStatus.APPROVED:
            return self
        return replace(self, status=VendorStatus.APPROVED, rejection_reason="")

    def suspend(self, reason: str) -> VendorStore:
        """Transition store to SUSPENDED with a required moderation reason."""
        cleaned_reason = reason.strip()
        if len(cleaned_reason) < 3:
            raise InvalidVendorTransitionError(
                "A suspension reason of at least 3 characters is required."
            )
        return replace(
            self,
            status=VendorStatus.SUSPENDED,
            rejection_reason=cleaned_reason,
        )
