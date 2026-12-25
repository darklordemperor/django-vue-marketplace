"""Domain repository contract for catalog categories, products, and SKUs."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from apps.catalog.domain.entities import (
    AutocompleteSuggestion,
    Category,
    Product,
    ProductImage,
    WishlistItem,
)
from apps.catalog.domain.value_objects import ProductStatus


@dataclass(frozen=True, slots=True)
class NewSkuSpec:
    """Validated specification for creating a ProductSku row."""

    sku_code: str
    price_satang: int
    attributes: dict[str, str]


@dataclass(frozen=True, slots=True)
class BulkProductSpec:
    """Specification for bulk-creating a Product and its JSONB SKUs."""

    store_id: UUID
    category_id: UUID
    name: str
    slug: str
    description: str
    status: ProductStatus
    skus: tuple[NewSkuSpec, ...]


@dataclass(frozen=True, slots=True)
class CreatedSkuRef:
    """Lightweight SKU identity returned after bulk product creation."""

    sku_id: UUID
    store_id: UUID
    sku_code: str
    product_name: str


@dataclass(frozen=True, slots=True)
class CheckoutSkuRecord:
    """Active SKU projection joined with its active Product for cart/checkout."""

    sku_id: UUID
    product_id: UUID
    store_id: UUID
    product_name: str
    product_slug: str
    sku_code: str
    unit_price_satang: int
    attributes: dict[str, str]


@dataclass(frozen=True, slots=True)
class PlatformCatalogCounts:
    """Single-query aggregated product and category counts."""

    active_products: int
    draft_products: int
    archived_products: int
    active_categories: int


@dataclass(frozen=True, slots=True)
class AttributeFacet:
    """Available JSONB attribute key and its distinct values across active SKUs."""

    key: str
    values: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CatalogFacets:
    """Aggregated storefront filter bounds (price range + JSONB SKU attribute facets)."""

    min_price_satang: int
    max_price_satang: int
    attributes: tuple[AttributeFacet, ...]


@dataclass(frozen=True, slots=True)
class ProductFilterCriteria:
    """Query criteria for public catalog search & filtering."""

    search: str = ""
    category_slug: str = ""
    store_id: UUID | None = None
    min_price_satang: int | None = None
    max_price_satang: int | None = None
    attributes: tuple[tuple[str, str], ...] = ()
    ordering: str = "newest"


class CatalogRepository(Protocol):
    """Persistence contract for Category and Product aggregates."""

    def exists_category_slug(self, slug: str) -> bool: ...

    def create_category(
        self,
        *,
        name: str,
        slug: str,
        description: str,
    ) -> Category: ...

    def get_category_by_id(self, category_id: UUID) -> Category | None: ...

    def list_active_categories(self) -> tuple[Category, ...]: ...

    def exists_product_slug(self, slug: str) -> bool: ...

    def find_existing_sku_code(self, sku_codes: set[str]) -> str | None: ...

    def create_product_with_skus(
        self,
        *,
        store_id: UUID,
        category_id: UUID,
        name: str,
        slug: str,
        description: str,
        status: ProductStatus,
        skus: tuple[NewSkuSpec, ...],
    ) -> Product: ...

    def get_product_by_id(self, product_id: UUID) -> Product | None: ...

    def get_active_product_by_slug(self, slug: str) -> Product | None: ...

    def update_product_status(self, product: Product) -> Product: ...

    def update_product_details(
        self,
        *,
        product_id: UUID,
        expected_version: int,
        name: str,
        description: str,
        category_id: UUID,
        sku_prices: dict[UUID, int],
    ) -> Product | None:
        """Save an edit and raise the version. None when the version is no longer current."""
        ...

    def list_seller_products(self, store_id: UUID) -> tuple[Product, ...]: ...

    def search_active_products(
        self,
        *,
        criteria: ProductFilterCriteria,
        offset: int,
        limit: int,
    ) -> tuple[tuple[Product, ...], int]: ...

    def search_active_products_cursor(
        self,
        *,
        criteria: ProductFilterCriteria,
        cursor_id: UUID | None,
        limit: int,
    ) -> tuple[tuple[Product, ...], str | None, bool]: ...

    def get_active_skus_by_ids(
        self,
        sku_ids: set[UUID],
    ) -> dict[UUID, CheckoutSkuRecord]: ...

    def get_platform_catalog_counts(self) -> PlatformCatalogCounts: ...

    def bulk_create_products_with_skus(
        self,
        specs: tuple[BulkProductSpec, ...],
    ) -> tuple[int, tuple[CreatedSkuRef, ...]]: ...

    def add_product_image(
        self,
        *,
        product_id: UUID,
        file_path: str,
        alt_text: str,
        sort_order: int,
        is_primary: bool,
        content_type: str,
        byte_size: int,
        thumbnail_path: str,
    ) -> ProductImage: ...

    def delete_product_image(
        self,
        *,
        product_id: UUID,
        image_id: UUID,
    ) -> ProductImage | None:
        """Returns the deleted image, or None when the product has no such image."""
        ...

    def get_catalog_facets(self, *, category_slug: str = "") -> CatalogFacets: ...

    def count_active_products_for_store(self, store_id: UUID) -> int: ...

    def autocomplete_active_products(
        self,
        *,
        term: str,
        limit: int = 6,
    ) -> tuple[AutocompleteSuggestion, ...]: ...


class WishlistRepository(Protocol):
    """Persistence contract for buyer wishlist items and back-in-stock alerts."""

    def list_for_user(self, user_id: UUID) -> tuple[tuple[WishlistItem, Product], ...]: ...

    def upsert_item(
        self,
        *,
        user_id: UUID,
        product_id: UUID,
        notify_back_in_stock: bool,
    ) -> WishlistItem: ...

    def remove_item(self, *, user_id: UUID, product_id: UUID) -> bool: ...

    def pop_back_in_stock_subscribers_for_sku(
        self,
        sku_id: UUID,
    ) -> tuple[str, tuple[UUID, ...]]: ...
