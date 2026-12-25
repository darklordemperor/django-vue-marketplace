"""DI container for the catalog bounded context."""

from apps.catalog.application.use_cases.bulk_seed import BulkSeedCatalogProductsUseCase
from apps.catalog.application.use_cases.create_category import CreateCategoryUseCase
from apps.catalog.application.use_cases.create_product import CreateSellerProductUseCase
from apps.catalog.application.use_cases.csv_and_flash_sales import (
    ClaimFlashSaleQuotaUseCase,
    CreateFlashSaleCampaignUseCase,
    ListActiveFlashSalesQuery,
    ListSellerImportJobsQuery,
    ProcessSellerCsvImportUseCase,
    ReleaseFlashSaleQuotaUseCase,
    RequeueStalledCsvImportsUseCase,
    StartSellerCsvImportUseCase,
)
from apps.catalog.application.use_cases.edit_product import EditProductUseCase
from apps.catalog.application.use_cases.manage_product_images import (
    DeleteProductImageUseCase,
    UploadProductImageUseCase,
)
from apps.catalog.application.use_cases.queries import (
    CountStoreActiveProductsQuery,
    GetActiveCheckoutSkusQuery,
    GetCatalogFacetsQuery,
    GetPlatformCatalogCountsQuery,
    GetProductSkuIdsQuery,
    GetPublicProductDetailQuery,
    ListActiveCategoriesQuery,
    ListSellerProductsQuery,
    SearchPublicCatalogCursorQuery,
    SearchPublicCatalogQuery,
)
from apps.catalog.application.use_cases.update_product_status import UpdateProductStatusUseCase
from apps.catalog.application.use_cases.wishlist import (
    AutocompleteCatalogQuery,
    ListBuyerWishlistQuery,
    PopBackInStockSubscribersUseCase,
    RemoveWishlistItemUseCase,
    UpsertWishlistItemUseCase,
)
from apps.catalog.infrastructure.adapters.flash_sale_gate import RedisFlashSaleQuotaGate
from apps.catalog.infrastructure.adapters.import_queue import CeleryCsvImportQueue
from apps.catalog.infrastructure.adapters.media_storage import LocalMediaStorageAdapter
from apps.catalog.infrastructure.adapters.module_adapters import (
    CatalogInventoryAdapter,
    CatalogVendorAdapter,
)
from apps.catalog.infrastructure.persistence.csv_and_flash_sales_repo import (
    DjangoCsvImportJobRepository,
    DjangoFlashSaleRepository,
)
from apps.catalog.infrastructure.persistence.repositories import (
    DjangoCatalogRepository,
    DjangoWishlistRepository,
)
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class CatalogContainer:
    """Factory wiring infrastructure adapters into catalog use cases and queries."""

    @staticmethod
    def create_category_use_case() -> CreateCategoryUseCase:
        return CreateCategoryUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
        )

    @staticmethod
    def create_seller_product_use_case() -> CreateSellerProductUseCase:
        return CreateSellerProductUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
        )

    @staticmethod
    def edit_product_use_case() -> EditProductUseCase:
        return EditProductUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            flash_repo=DjangoFlashSaleRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
        )

    @staticmethod
    def update_product_status_use_case() -> UpdateProductStatusUseCase:
        return UpdateProductStatusUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
        )

    @staticmethod
    def upload_product_image_use_case() -> UploadProductImageUseCase:
        return UploadProductImageUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def delete_product_image_use_case() -> DeleteProductImageUseCase:
        return DeleteProductImageUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def list_active_categories_query() -> ListActiveCategoriesQuery:
        return ListActiveCategoriesQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def search_public_catalog_query() -> SearchPublicCatalogQuery:
        return SearchPublicCatalogQuery(
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def search_public_catalog_cursor_query() -> SearchPublicCatalogCursorQuery:
        return SearchPublicCatalogCursorQuery(
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def get_catalog_facets_query() -> GetCatalogFacetsQuery:
        return GetCatalogFacetsQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def get_public_product_detail_query() -> GetPublicProductDetailQuery:
        return GetPublicProductDetailQuery(
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def list_seller_products_query() -> ListSellerProductsQuery:
        return ListSellerProductsQuery(
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def get_active_checkout_skus_query() -> GetActiveCheckoutSkusQuery:
        return GetActiveCheckoutSkusQuery(
            catalog_repo=DjangoCatalogRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            flash_sale_repo=DjangoFlashSaleRepository(),
        )

    @staticmethod
    def get_platform_catalog_counts_query() -> GetPlatformCatalogCountsQuery:
        return GetPlatformCatalogCountsQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def count_store_active_products_query() -> CountStoreActiveProductsQuery:
        return CountStoreActiveProductsQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def get_product_sku_ids_query() -> GetProductSkuIdsQuery:
        return GetProductSkuIdsQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def bulk_seed_products_use_case() -> BulkSeedCatalogProductsUseCase:
        return BulkSeedCatalogProductsUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            inventory_port=CatalogInventoryAdapter(),
        )

    @staticmethod
    def autocomplete_catalog_query() -> AutocompleteCatalogQuery:
        return AutocompleteCatalogQuery(catalog_repo=DjangoCatalogRepository())

    @staticmethod
    def list_buyer_wishlist_query() -> ListBuyerWishlistQuery:
        return ListBuyerWishlistQuery(
            wishlist_repo=DjangoWishlistRepository(),
            vendor_port=CatalogVendorAdapter(),
            inventory_port=CatalogInventoryAdapter(),
            media_storage=LocalMediaStorageAdapter(),
        )

    @staticmethod
    def upsert_wishlist_item_use_case() -> UpsertWishlistItemUseCase:
        return UpsertWishlistItemUseCase(
            uow=DjangoUnitOfWork(),
            wishlist_repo=DjangoWishlistRepository(),
        )

    @staticmethod
    def remove_wishlist_item_use_case() -> RemoveWishlistItemUseCase:
        return RemoveWishlistItemUseCase(
            uow=DjangoUnitOfWork(),
            wishlist_repo=DjangoWishlistRepository(),
        )

    @staticmethod
    def pop_back_in_stock_subscribers_use_case() -> PopBackInStockSubscribersUseCase:
        return PopBackInStockSubscribersUseCase(wishlist_repo=DjangoWishlistRepository())

    @staticmethod
    def start_seller_csv_import_use_case() -> StartSellerCsvImportUseCase:
        return StartSellerCsvImportUseCase(
            vendor_port=CatalogVendorAdapter(),
            import_repo=DjangoCsvImportJobRepository(),
            import_queue=CeleryCsvImportQueue(),
        )

    @staticmethod
    def requeue_stalled_csv_imports_use_case() -> RequeueStalledCsvImportsUseCase:
        return RequeueStalledCsvImportsUseCase(
            import_repo=DjangoCsvImportJobRepository(),
            import_queue=CeleryCsvImportQueue(),
        )

    @staticmethod
    def process_seller_csv_import_use_case() -> ProcessSellerCsvImportUseCase:
        return ProcessSellerCsvImportUseCase(
            uow=DjangoUnitOfWork(),
            catalog_repo=DjangoCatalogRepository(),
            import_repo=DjangoCsvImportJobRepository(),
            create_product_uc=CatalogContainer.create_seller_product_use_case(),
        )

    @staticmethod
    def list_seller_import_jobs_query() -> ListSellerImportJobsQuery:
        return ListSellerImportJobsQuery(
            vendor_port=CatalogVendorAdapter(),
            import_repo=DjangoCsvImportJobRepository(),
        )

    @staticmethod
    def list_active_flash_sales_query() -> ListActiveFlashSalesQuery:
        return ListActiveFlashSalesQuery(flash_repo=DjangoFlashSaleRepository())

    @staticmethod
    def create_flash_sale_campaign_use_case() -> CreateFlashSaleCampaignUseCase:
        return CreateFlashSaleCampaignUseCase(flash_repo=DjangoFlashSaleRepository())

    @staticmethod
    def release_flash_sale_quota_use_case() -> ReleaseFlashSaleQuotaUseCase:
        return ReleaseFlashSaleQuotaUseCase(
            flash_repo=DjangoFlashSaleRepository(),
            quota_gate=RedisFlashSaleQuotaGate(),
        )

    @staticmethod
    def claim_flash_sale_quota_use_case() -> ClaimFlashSaleQuotaUseCase:
        return ClaimFlashSaleQuotaUseCase(
            flash_repo=DjangoFlashSaleRepository(),
            quota_gate=RedisFlashSaleQuotaGate(),
        )
