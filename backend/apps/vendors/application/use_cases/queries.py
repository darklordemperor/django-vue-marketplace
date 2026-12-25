"""Read queries for vendor stores (both HTTP presentation and cross-module ports)."""

from uuid import UUID

from apps.vendors.application.dto import PublicVendorStoreResult, VendorStoreResult
from apps.vendors.application.ports import VendorCatalogCountPort
from apps.vendors.domain.exceptions import VendorStoreNotFoundError
from apps.vendors.domain.repositories import PlatformVendorCounts, VendorRepository
from apps.vendors.domain.value_objects import VendorStatus


class GetMyVendorStoreQuery:
    """Returns the caller's vendor store (any status), or raises VendorStoreNotFoundError."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, owner_user_id: UUID) -> VendorStoreResult:
        store = self._vendor_repo.get_by_owner_id(owner_user_id)
        if store is None:
            raise VendorStoreNotFoundError()
        return VendorStoreResult.from_entity(store)


class RequireApprovedVendorByOwnerQuery:
    """Cross-module read query verifying an actor owns an APPROVED vendor store."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, owner_user_id: UUID) -> VendorStoreResult:
        store = self._vendor_repo.get_by_owner_id(owner_user_id)
        if store is None:
            raise VendorStoreNotFoundError()
        store.ensure_approved()
        return VendorStoreResult.from_entity(store)


class RequireVendorForOrdersQuery:
    """Cross-module query for work on orders already placed; a suspended store may do it."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, owner_user_id: UUID) -> VendorStoreResult:
        store = self._vendor_repo.get_by_owner_id(owner_user_id)
        if store is None:
            raise VendorStoreNotFoundError()
        store.ensure_can_finish_orders()
        return VendorStoreResult.from_entity(store)


class GetVendorMapByIdsQuery:
    """Batched lookup returning {store_id: VendorStoreResult} without N+1 queries."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, store_ids: set[UUID]) -> dict[UUID, VendorStoreResult]:
        if not store_ids:
            return {}
        entities = self._vendor_repo.get_by_ids(store_ids)
        return {sid: VendorStoreResult.from_entity(store) for sid, store in entities.items()}


class QuoteShippingFeesQuery:
    """Works out what each store charges to ship goods worth the given amount.

    The cart and checkout both ask here, so they always agree on the total.
    """

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, goods_satang_by_store: dict[UUID, int]) -> dict[UUID, int]:
        if not goods_satang_by_store:
            return {}
        stores = self._vendor_repo.get_by_ids(set(goods_satang_by_store))
        return {
            store_id: stores[store_id].shipping.fee_for(goods_satang)
            for store_id, goods_satang in goods_satang_by_store.items()
            if store_id in stores
        }


class ListVendorStoresQuery:
    """Admin query listing vendor stores optionally filtered by VendorStatus."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, *, status: VendorStatus | None = None) -> tuple[VendorStoreResult, ...]:
        stores = self._vendor_repo.list_stores(status=status)
        return tuple(VendorStoreResult.from_entity(s) for s in stores)


class GetPlatformVendorCountsQuery:
    """Cross-module query returning aggregated platform vendor store counts."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self) -> PlatformVendorCounts:
        return self._vendor_repo.get_platform_vendor_counts()


class FindApprovedVendorBySlugQuery:
    """Cross-module read query looking up an approved store by public slug."""

    def __init__(self, *, vendor_repo: VendorRepository) -> None:
        self._vendor_repo = vendor_repo

    def execute(self, slug: str) -> VendorStoreResult | None:
        store = self._vendor_repo.get_approved_by_slug(slug)
        return VendorStoreResult.from_entity(store) if store is not None else None


class GetPublicVendorStoreQuery:
    """Public storefront profile query returning approved store details + product count."""

    def __init__(
        self,
        *,
        vendor_repo: VendorRepository,
        catalog_count_port: VendorCatalogCountPort,
    ) -> None:
        self._vendor_repo = vendor_repo
        self._catalog_count_port = catalog_count_port

    def execute(self, slug: str) -> PublicVendorStoreResult:
        store = self._vendor_repo.get_approved_by_slug(slug)
        if store is None:
            raise VendorStoreNotFoundError()
        active_count = self._catalog_count_port.count_active_products(store.id)
        return PublicVendorStoreResult(
            id=store.id,
            store_name=store.store_name,
            slug=store.slug,
            description=store.description,
            active_product_count=active_count,
            shipping_fee_satang=store.shipping.fee_satang,
            free_shipping_from_satang=store.shipping.free_from_satang,
            created_at=store.created_at,
        )
