"""Cross-module outbound ports required by the vendors application layer."""

from typing import Protocol
from uuid import UUID


class AccountRolePromotionPort(Protocol):
    """Outbound port to upgrade an approved vendor applicant to SELLER role."""

    def promote_to_seller(self, user_id: UUID) -> None: ...


class VendorCatalogCountPort(Protocol):
    """Outbound port counting active storefront products belonging to a vendor store."""

    def count_active_products(self, store_id: UUID) -> int: ...
