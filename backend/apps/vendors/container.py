"""DI container for the vendors bounded context."""

from apps.vendors.application.use_cases.apply_for_vendor import ApplyForVendorStoreUseCase
from apps.vendors.application.use_cases.edit_store import EditVendorStoreUseCase
from apps.vendors.application.use_cases.queries import (
    FindApprovedVendorBySlugQuery,
    GetMyVendorStoreQuery,
    GetPlatformVendorCountsQuery,
    GetPublicVendorStoreQuery,
    GetVendorMapByIdsQuery,
    ListVendorStoresQuery,
    QuoteShippingFeesQuery,
    RequireApprovedVendorByOwnerQuery,
    RequireVendorForOrdersQuery,
)
from apps.vendors.application.use_cases.review_vendor_store import ReviewVendorStoreUseCase
from apps.vendors.infrastructure.adapters.account_role_adapter import (
    AccountRolePromotionAdapter,
)
from apps.vendors.infrastructure.adapters.catalog_count_adapter import (
    VendorCatalogCountAdapter,
)
from apps.vendors.infrastructure.persistence.repositories import DjangoVendorRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class VendorsContainer:
    """Factory wiring infrastructure adapters into vendor use cases and queries."""

    @staticmethod
    def apply_for_vendor_use_case() -> ApplyForVendorStoreUseCase:
        return ApplyForVendorStoreUseCase(
            uow=DjangoUnitOfWork(),
            vendor_repo=DjangoVendorRepository(),
        )

    @staticmethod
    def review_vendor_store_use_case() -> ReviewVendorStoreUseCase:
        return ReviewVendorStoreUseCase(
            uow=DjangoUnitOfWork(),
            vendor_repo=DjangoVendorRepository(),
            account_role_port=AccountRolePromotionAdapter(),
        )

    @staticmethod
    def get_my_vendor_store_query() -> GetMyVendorStoreQuery:
        return GetMyVendorStoreQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def require_approved_vendor_by_owner_query() -> RequireApprovedVendorByOwnerQuery:
        return RequireApprovedVendorByOwnerQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def require_vendor_for_orders_query() -> RequireVendorForOrdersQuery:
        return RequireVendorForOrdersQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def edit_vendor_store_use_case() -> EditVendorStoreUseCase:
        return EditVendorStoreUseCase(uow=DjangoUnitOfWork(), vendor_repo=DjangoVendorRepository())

    @staticmethod
    def quote_shipping_fees_query() -> QuoteShippingFeesQuery:
        return QuoteShippingFeesQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def get_vendor_map_by_ids_query() -> GetVendorMapByIdsQuery:
        return GetVendorMapByIdsQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def list_vendor_stores_query() -> ListVendorStoresQuery:
        return ListVendorStoresQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def get_platform_vendor_counts_query() -> GetPlatformVendorCountsQuery:
        return GetPlatformVendorCountsQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def find_approved_vendor_by_slug_query() -> FindApprovedVendorBySlugQuery:
        return FindApprovedVendorBySlugQuery(vendor_repo=DjangoVendorRepository())

    @staticmethod
    def get_public_vendor_store_query() -> GetPublicVendorStoreQuery:
        return GetPublicVendorStoreQuery(
            vendor_repo=DjangoVendorRepository(),
            catalog_count_port=VendorCatalogCountAdapter(),
        )
