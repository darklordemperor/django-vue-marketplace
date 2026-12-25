"""Read queries for public catalog browsing, facets, and seller catalog management."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from apps.catalog.application.dto import (
    CategoryResult,
    CheckoutSkuSnapshot,
    CursorProductPageResult,
    ImageUrls,
    ProductDetailResult,
    ProductSummaryResult,
)
from apps.catalog.application.ports import (
    CatalogInventoryPort,
    CatalogVendorPort,
    MediaStoragePort,
)
from apps.catalog.application.use_cases.csv_and_flash_sales import FlashSaleRepositoryPort
from apps.catalog.domain.entities import Product
from apps.catalog.domain.exceptions import ProductNotFoundError
from apps.catalog.domain.repositories import (
    CatalogFacets,
    CatalogRepository,
    PlatformCatalogCounts,
    ProductFilterCriteria,
)
from shared_kernel.application.pagination import PagedResult, PageParams


def _build_image_urls(
    product: Product,
    media_storage: MediaStoragePort | None,
) -> dict[UUID, ImageUrls]:
    if media_storage is None:
        return {}
    return {
        img.id: ImageUrls(
            full=media_storage.build_public_url(img.file_path),
            thumbnail=media_storage.build_public_url(img.list_path),
        )
        for img in product.images
    }


def _build_summaries(
    products: tuple[Product, ...],
    *,
    vendor_port: CatalogVendorPort,
    inventory_port: CatalogInventoryPort,
    media_storage: MediaStoragePort | None = None,
) -> tuple[ProductSummaryResult, ...]:
    if not products:
        return ()
    store_ids = {p.store_id for p in products}
    sku_ids = {sku.id for p in products for sku in p.skus}

    store_display = vendor_port.get_store_display_map(store_ids)
    stock_map = inventory_port.get_available_map(sku_ids)

    def _primary_url(product: Product) -> str | None:
        path = product.primary_image_path
        if path is None:
            return None
        if media_storage is None:
            return f"/media/{path}"
        return media_storage.build_public_url(path)

    return tuple(
        ProductSummaryResult(
            id=p.id,
            store_id=p.store_id,
            store_name=(
                store_display[p.store_id].store_name
                if p.store_id in store_display
                else "Marketplace Seller"
            ),
            store_slug=(
                store_display[p.store_id].store_slug if p.store_id in store_display else ""
            ),
            category_id=p.category_id,
            category_name=p.category_name,
            category_slug=p.category_slug,
            name=p.name,
            slug=p.slug,
            status=p.status,
            min_price_satang=p.min_price_satang,
            sku_count=len(p.skus),
            total_available_qty=sum(stock_map.get(s.id, 0) for s in p.skus),
            primary_image_url=_primary_url(p),
            created_at=p.created_at,
        )
        for p in products
    )


class ListActiveCategoriesQuery:
    """Public query listing active categories."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self) -> tuple[CategoryResult, ...]:
        categories = self._catalog_repo.list_active_categories()
        return tuple(CategoryResult.from_entity(c) for c in categories)


class SearchPublicCatalogQuery:
    """Paginated, filterable public storefront query (zero N+1 queries)."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        media_storage: MediaStoragePort | None = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._media_storage = media_storage

    def execute(
        self,
        *,
        criteria: ProductFilterCriteria,
        page_params: PageParams,
        store_slug: str = "",
    ) -> PagedResult[ProductSummaryResult]:
        norm = page_params.normalized(max_page_size=48)
        effective_criteria = criteria

        if store_slug.strip() and effective_criteria.store_id is None:
            resolved_id = self._vendor_port.get_approved_store_id_by_slug(store_slug.strip())
            if resolved_id is None:
                return PagedResult(
                    items=(),
                    total_count=0,
                    page=norm.page,
                    page_size=norm.page_size,
                )
            effective_criteria = replace(effective_criteria, store_id=resolved_id)

        products, total_count = self._catalog_repo.search_active_products(
            criteria=effective_criteria,
            offset=norm.offset,
            limit=norm.page_size,
        )
        summaries = _build_summaries(
            products,
            vendor_port=self._vendor_port,
            inventory_port=self._inventory_port,
            media_storage=self._media_storage,
        )
        return PagedResult(
            items=summaries,
            total_count=total_count,
            page=norm.page,
            page_size=norm.page_size,
        )


class SearchPublicCatalogCursorQuery:
    """Keyset/cursor paginated catalog query leveraging PostgreSQL 18 UUIDv7 PK ordering."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        media_storage: MediaStoragePort | None = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._media_storage = media_storage

    def execute(
        self,
        *,
        criteria: ProductFilterCriteria,
        cursor_id: UUID | None,
        limit: int = 12,
        store_slug: str = "",
    ) -> CursorProductPageResult:
        safe_limit = max(1, min(limit, 48))
        effective_criteria = criteria

        if store_slug.strip() and effective_criteria.store_id is None:
            resolved_id = self._vendor_port.get_approved_store_id_by_slug(store_slug.strip())
            if resolved_id is None:
                return CursorProductPageResult(
                    items=(),
                    next_cursor=None,
                    has_more=False,
                    page_size=safe_limit,
                )
            effective_criteria = replace(effective_criteria, store_id=resolved_id)

        products, next_cursor, has_more = self._catalog_repo.search_active_products_cursor(
            criteria=effective_criteria,
            cursor_id=cursor_id,
            limit=safe_limit,
        )
        summaries = _build_summaries(
            products,
            vendor_port=self._vendor_port,
            inventory_port=self._inventory_port,
            media_storage=self._media_storage,
        )
        return CursorProductPageResult(
            items=summaries,
            next_cursor=next_cursor,
            has_more=has_more,
            page_size=safe_limit,
        )


class GetCatalogFacetsQuery:
    """Public query returning price bounds and JSONB SKU attribute facets."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self, *, category_slug: str = "") -> CatalogFacets:
        return self._catalog_repo.get_catalog_facets(category_slug=category_slug)


class GetPublicProductDetailQuery:
    """Public product detail query returning JSONB SKU variants, images, and live stock."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        media_storage: MediaStoragePort | None = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._media_storage = media_storage

    def execute(self, slug: str) -> ProductDetailResult:
        product = self._catalog_repo.get_active_product_by_slug(slug)
        if product is None:
            raise ProductNotFoundError()
        store_display = self._vendor_port.get_store_display_map({product.store_id})
        store_info = store_display.get(product.store_id)
        stock_map = self._inventory_port.get_available_map({s.id for s in product.skus})
        return ProductDetailResult.from_entity(
            product,
            store_name=store_info.store_name if store_info else "Marketplace Seller",
            store_slug=store_info.store_slug if store_info else "",
            stock_map=stock_map,
            image_urls=_build_image_urls(product, self._media_storage),
        )


class ListSellerProductsQuery:
    """Seller portal query listing all products (draft/active/archived) for own store."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        media_storage: MediaStoragePort | None = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._media_storage = media_storage

    def execute(self, actor_user_id: UUID) -> tuple[ProductDetailResult, ...]:
        store = self._vendor_port.require_approved_store(actor_user_id)
        products = self._catalog_repo.list_seller_products(store.store_id)
        sku_ids = {s.id for p in products for s in p.skus}
        stock_map = self._inventory_port.get_available_map(sku_ids)
        return tuple(
            ProductDetailResult.from_entity(
                p,
                store_name=store.store_name,
                store_slug=store.store_slug,
                stock_map=stock_map,
                image_urls=_build_image_urls(p, self._media_storage),
            )
            for p in products
        )


class GetActiveCheckoutSkusQuery:
    """Cross-module batched lookup returning sellable SKUs in approved stores."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        flash_sale_repo: FlashSaleRepositoryPort | None = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._flash_sale_repo = flash_sale_repo

    def execute(self, sku_ids: set[UUID]) -> dict[UUID, CheckoutSkuSnapshot]:
        if not sku_ids:
            return {}
        records = self._catalog_repo.get_active_skus_by_ids(sku_ids)
        if not records:
            return {}

        approved_stores = self._vendor_port.get_approved_store_names(
            {r.store_id for r in records.values()}
        )
        stock_map = self._inventory_port.get_available_map(set(records.keys()))
        flash_price_map = (
            self._flash_sale_repo.get_active_sale_price_map(
                sku_ids=set(records.keys()),
                now=datetime.now(UTC),
            )
            if self._flash_sale_repo is not None
            else {}
        )

        snapshots: dict[UUID, CheckoutSkuSnapshot] = {}
        for sku_id, rec in records.items():
            store_name = approved_stores.get(rec.store_id)
            if store_name is None:
                continue
            effective_price = flash_price_map.get(sku_id, rec.unit_price_satang)
            snapshots[sku_id] = CheckoutSkuSnapshot(
                sku_id=rec.sku_id,
                product_id=rec.product_id,
                store_id=rec.store_id,
                store_name=store_name,
                product_name=rec.product_name,
                product_slug=rec.product_slug,
                sku_code=rec.sku_code,
                unit_price_satang=effective_price,
                attributes=dict(rec.attributes),
                available_qty=stock_map.get(sku_id, 0),
            )
        return snapshots


class GetPlatformCatalogCountsQuery:
    """Cross-module query returning aggregated product and category counts."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self) -> PlatformCatalogCounts:
        return self._catalog_repo.get_platform_catalog_counts()


class CountStoreActiveProductsQuery:
    """Cross-module query counting active storefront products for a vendor store."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self, store_id: UUID) -> int:
        return self._catalog_repo.count_active_products_for_store(store_id)


class GetProductSkuIdsQuery:
    """Cross-module query returning all SKU UUIDs belonging to a product."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self, product_id: UUID) -> set[UUID]:
        product = self._catalog_repo.get_product_by_id(product_id)
        if product is None:
            return set()
        return {sku.id for sku in product.skus}
