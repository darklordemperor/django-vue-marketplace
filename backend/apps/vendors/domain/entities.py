"""Pure domain entity for VendorStore."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.vendors.domain.exceptions import (
    InvalidVendorTransitionError,
    VendorStoreNotApprovedError,
)
from apps.vendors.domain.value_objects import ShippingPolicy, VendorStatus
from shared_kernel.domain.exceptions import ValidationDomainError


def clean_store_name(store_name: str) -> str:
    cleaned = store_name.strip()
    if len(cleaned) < 3:
        raise ValidationDomainError("Store name must be at least 3 characters.")
    return cleaned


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
    shipping: ShippingPolicy = ShippingPolicy()

    def ensure_approved(self) -> None:
        """Guard ensuring only approved storefronts can manage catalog/inventory."""
        if self.status != VendorStatus.APPROVED:
            raise VendorStoreNotApprovedError(self.status.value)

    def ensure_can_finish_orders(self) -> None:
        """A suspended store sells nothing new but still owes buyers what they paid for."""
        if self.status not in {VendorStatus.APPROVED, VendorStatus.SUSPENDED}:
            raise VendorStoreNotApprovedError(self.status.value)

    def approve(self) -> VendorStore:
        """Transition store from PENDING or SUSPENDED to APPROVED."""
        if self.status == VendorStatus.APPROVED:
            return self
        return replace(self, status=VendorStatus.APPROVED, rejection_reason="")

    def edit(
        self, *, store_name: str, description: str, shipping: ShippingPolicy
    ) -> VendorStore:
        """Change what buyers see. The slug stays, so existing links keep working."""
        self.ensure_approved()
        return replace(
            self,
            store_name=clean_store_name(store_name),
            description=description.strip(),
            shipping=shipping,
        )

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
