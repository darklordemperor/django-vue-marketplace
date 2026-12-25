"""Pure domain entities for Category, Product, and ProductSku."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.catalog.domain.exceptions import ProductNotFoundError
from apps.catalog.domain.value_objects import ProductStatus


@dataclass(frozen=True, slots=True)
class Category:
    """Storage-neutral product category entity."""

    id: UUID
    name: str
    slug: str
    description: str
    is_active: bool
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ProductSku:
    """Storage-neutral SKU variant entity carrying JSON-compatible attributes."""

    id: UUID
    product_id: UUID
    sku_code: str
    price_satang: int
    attributes: dict[str, str]
    is_active: bool


@dataclass(frozen=True, slots=True)
class ProductImage:
    """Storage-neutral product gallery image entity."""

    id: UUID
    product_id: UUID
    file_path: str
    alt_text: str
    sort_order: int
    is_primary: bool
    content_type: str
    byte_size: int
    created_at: datetime
    thumbnail_path: str = ""

    @property
    def list_path(self) -> str:
        """The small copy when there is one."""
        return self.thumbnail_path or self.file_path


@dataclass(frozen=True, slots=True)
class Product:
    """Storage-neutral Product aggregate root with its SKU variants and gallery images."""

    id: UUID
    store_id: UUID
    category_id: UUID
    category_name: str
    category_slug: str
    name: str
    slug: str
    description: str
    status: ProductStatus
    min_price_satang: int
    skus: tuple[ProductSku, ...]
    created_at: datetime
    updated_at: datetime
    images: tuple[ProductImage, ...] = ()
    # Goes up by one on every edit, so an edit based on an old page can be refused
    version: int = 1

    @property
    def primary_image_path(self) -> str | None:
        """The picture shown for this product in lists."""
        for img in self.images:
            if img.is_primary:
                return img.list_path
        return self.images[0].list_path if self.images else None

    def ensure_owned_by(self, store_id: UUID) -> None:
        """Guard tenant ownership: cross-store probes raise 404 NotFound."""
        if self.store_id != store_id:
            raise ProductNotFoundError()

    def transition_status(self, target: ProductStatus) -> Product:
        """Update publication lifecycle status."""
        return replace(self, status=target)


@dataclass(frozen=True, slots=True)
class AutocompleteSuggestion:
    """Compact ranked search suggestion returned by pg_trgm + FTS autocomplete."""

    id: UUID
    name: str
    slug: str
    category_name: str
    min_price_satang: int


@dataclass(frozen=True, slots=True)
class WishlistItem:
    """Buyer saved product bookmark with optional back-in-stock alert flag."""

    id: UUID
    user_id: UUID
    product_id: UUID
    notify_back_in_stock: bool
    created_at: datetime
