"""Domain repository protocol for vendor stores."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from apps.vendors.domain.entities import VendorStore
from apps.vendors.domain.value_objects import VendorStatus


@dataclass(frozen=True, slots=True)
class PlatformVendorCounts:
    """Single-query vendor store counts grouped by moderation status."""

    total_stores: int
    pending_stores: int
    approved_stores: int
    suspended_stores: int


class VendorRepository(Protocol):
    """Persistence contract for VendorStore aggregates."""

    def get_by_id(self, store_id: UUID) -> VendorStore | None: ...

    def get_for_update(self, store_id: UUID) -> VendorStore | None: ...

    def get_by_owner_id(self, owner_user_id: UUID) -> VendorStore | None: ...

    def get_by_owner_for_update(self, owner_user_id: UUID) -> VendorStore | None: ...

    def get_by_ids(self, store_ids: set[UUID]) -> dict[UUID, VendorStore]: ...

    def get_approved_by_slug(self, slug: str) -> VendorStore | None: ...

    def exists_by_slug(self, slug: str) -> bool: ...

    def create_store(
        self,
        *,
        owner_user_id: UUID,
        store_name: str,
        slug: str,
        description: str,
    ) -> VendorStore: ...

    def save_status(self, store: VendorStore) -> VendorStore: ...

    def save_details(self, store: VendorStore) -> VendorStore: ...

    def list_stores(self, *, status: VendorStatus | None = None) -> tuple[VendorStore, ...]: ...

    def get_platform_vendor_counts(self) -> PlatformVendorCounts: ...
