"""Application commands and output DTOs for catalog."""

from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple
from uuid import UUID

from apps.catalog.domain.entities import Category, Product, ProductImage, ProductSku
from apps.catalog.domain.value_objects import ProductStatus


@dataclass(frozen=True, slots=True)
class CreateCategoryCommand:
    """Admin command to create a marketplace category."""

    name: str
    slug: str | None
    description: str = ""


@dataclass(frozen=True, slots=True)
class CategoryResult:
    """Read-only category representation."""

    id: UUID
    name: str
    slug: str
    description: str
    is_active: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: Category) -> CategoryResult:
        return cls(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            description=entity.description,
            is_active=entity.is_active,
            created_at=entity.created_at,
        )


@dataclass(frozen=True, slots=True)
class CreateSkuInput:
    """Input specification for a single SKU variant during product creation."""

    sku_code: str
    price_satang: int
    initial_stock: int
    attributes: dict[str, str]


@dataclass(frozen=True, slots=True)
class CreateSellerProductCommand:
    """Seller command to create a product with 1..N JSONB SKU variants."""

    actor_user_id: UUID
    category_id: UUID
    name: str
    slug: str | None
    description: str
    publish_immediately: bool
    skus: tuple[CreateSkuInput, ...]


@dataclass(frozen=True, slots=True)
class UpdateProductStatusCommand:
    """Seller command to publish or archive an owned product."""

    actor_user_id: UUID
    product_id: UUID
    status: ProductStatus


@dataclass(frozen=True, slots=True)
class EditProductCommand:
    """Seller command to change an owned product. None leaves a field as it is."""

    actor_user_id: UUID
    product_id: UUID
    expected_version: int
    name: str | None = None
    description: str | None = None
    category_id: UUID | None = None
    sku_prices: tuple[tuple[UUID, int], ...] = ()


@dataclass(frozen=True, slots=True)
class CheckoutSkuSnapshot:
    """Cross-module active SKU snapshot enriched with vendor name and live stock."""

    sku_id: UUID
    product_id: UUID
    store_id: UUID
    store_name: str
    product_name: str
    product_slug: str
    sku_code: str
    unit_price_satang: int
    attributes: dict[str, str]
    available_qty: int



@dataclass(frozen=True, slots=True)
class ProductSkuViewResult:
    """SKU representation enriched with live available stock count."""

    id: UUID
    sku_code: str
    price_satang: int
    attributes: dict[str, str]
    is_active: bool
    available_qty: int

    @classmethod
    def from_entity(cls, sku: ProductSku, *, available_qty: int) -> ProductSkuViewResult:
        return cls(
            id=sku.id,
            sku_code=sku.sku_code,
            price_satang=sku.price_satang,
            attributes=dict(sku.attributes),
            is_active=sku.is_active,
            available_qty=available_qty,
        )


@dataclass(frozen=True, slots=True)
class UploadProductImageCommand:
    """Seller command to upload a gallery image for an owned product."""

    actor_user_id: UUID
    product_id: UUID
    filename: str
    raw_bytes: bytes
    declared_content_type: str
    alt_text: str = ""
    is_primary: bool = False
    # A smaller copy for product lists; without it, lists show the full image
    thumbnail_bytes: bytes | None = None


@dataclass(frozen=True, slots=True)
class DeleteProductImageCommand:
    """Seller command to remove a gallery image from an owned product."""

    actor_user_id: UUID
    product_id: UUID
    image_id: UUID


class ImageUrls(NamedTuple):
    """Public addresses of one gallery image."""

    full: str
    thumbnail: str


@dataclass(frozen=True, slots=True)
class ProductImageResult:
    """Wire-ready product image representation."""

    id: UUID
    url: str
    thumbnail_url: str
    alt_text: str
    sort_order: int
    is_primary: bool
    content_type: str
    byte_size: int

    @classmethod
    def from_entity(
        cls, entity: ProductImage, *, url: str, thumbnail_url: str
    ) -> ProductImageResult:
        return cls(
            id=entity.id,
            url=url,
            thumbnail_url=thumbnail_url,
            alt_text=entity.alt_text,
            sort_order=entity.sort_order,
            is_primary=entity.is_primary,
            content_type=entity.content_type,
            byte_size=entity.byte_size,
        )


@dataclass(frozen=True, slots=True)
class ProductSummaryResult:
    """Compact list card projection avoiding overfetching full SKU payloads."""

    id: UUID
    store_id: UUID
    store_name: str
    store_slug: str
    category_id: UUID
    category_name: str
    category_slug: str
    name: str
    slug: str
    status: ProductStatus
    min_price_satang: int
    sku_count: int
    total_available_qty: int
    primary_image_url: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class CursorProductPageResult:
    """UUIDv7 keyset-paginated catalog envelope."""

    items: tuple[ProductSummaryResult, ...]
    next_cursor: str | None
    has_more: bool
    page_size: int


@dataclass(frozen=True, slots=True)
class ProductDetailResult:
    """Full product detail including all JSONB SKU variants, images, and live stock."""

    id: UUID
    store_id: UUID
    store_name: str
    store_slug: str
    category_id: UUID
    category_name: str
    category_slug: str
    name: str
    slug: str
    description: str
    status: ProductStatus
    min_price_satang: int
    skus: tuple[ProductSkuViewResult, ...]
    images: tuple[ProductImageResult, ...]
    created_at: datetime
    updated_at: datetime
    version: int

    @classmethod
    def from_entity(
        cls,
        product: Product,
        *,
        store_name: str,
        stock_map: dict[UUID, int],
        store_slug: str = "",
        image_urls: dict[UUID, ImageUrls] | None = None,
    ) -> ProductDetailResult:
        sku_views = tuple(
            ProductSkuViewResult.from_entity(sku, available_qty=stock_map.get(sku.id, 0))
            for sku in product.skus
        )
        url_map = image_urls or {}

        def to_view(img: ProductImage) -> ProductImageResult:
            urls = url_map.get(img.id) or ImageUrls(
                full=f"/media/{img.file_path}", thumbnail=f"/media/{img.list_path}"
            )
            return ProductImageResult.from_entity(
                img, url=urls.full, thumbnail_url=urls.thumbnail
            )

        return cls(
            id=product.id,
            store_id=product.store_id,
            store_name=store_name,
            store_slug=store_slug,
            category_id=product.category_id,
            category_name=product.category_name,
            category_slug=product.category_slug,
            name=product.name,
            slug=product.slug,
            description=product.description,
            status=product.status,
            min_price_satang=product.min_price_satang,
            skus=sku_views,
            images=tuple(to_view(img) for img in product.images),
            created_at=product.created_at,
            updated_at=product.updated_at,
            version=product.version,
        )
