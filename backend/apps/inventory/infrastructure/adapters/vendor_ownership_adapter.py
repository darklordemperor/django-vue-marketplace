"""Adapter bridging inventory VendorOwnershipPort to vendors application layer."""

from uuid import UUID

from apps.vendors.container import VendorsContainer


class VendorOwnershipAdapter:
    """Resolves approved store ID via vendors query without touching vendors ORM models."""

    def require_approved_store_id(self, owner_user_id: UUID) -> UUID:
        store = VendorsContainer.require_approved_vendor_by_owner_query().execute(owner_user_id)
        return store.id
