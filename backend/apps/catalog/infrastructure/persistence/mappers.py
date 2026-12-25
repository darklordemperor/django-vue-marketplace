"""ORM <-> Domain Entity mappers for Category, Product, ProductSku, and ProductImage."""

from apps.catalog.domain.entities import Category, Product, ProductImage, ProductSku
from apps.catalog.domain.value_objects import ProductStatus
from apps.catalog.infrastructure.persistence.models import (
    CategoryModel,
    ProductImageModel,
    ProductModel,
    ProductSkuModel,
)


class CatalogMapper:
    """Translates catalog ORM records (with prefetched relations) into pure entities."""

    @staticmethod
    def category_to_domain(record: CategoryModel) -> Category:
        return Category(
            id=record.id,
            name=record.name,
            slug=record.slug,
            description=record.description,
            is_active=record.is_active,
            created_at=record.created_at,
        )

    @staticmethod
    def sku_to_domain(record: ProductSkuModel) -> ProductSku:
        raw_attrs = record.attributes if isinstance(record.attributes, dict) else {}
        return ProductSku(
            id=record.id,
            product_id=record.product_id,
            sku_code=record.sku_code,
            price_satang=int(record.price_satang),
            attributes={str(k): str(v) for k, v in raw_attrs.items()},
            is_active=record.is_active,
        )

    @staticmethod
    def image_to_domain(record: ProductImageModel) -> ProductImage:
        return ProductImage(
            id=record.id,
            product_id=record.product_id,
            file_path=record.file_path,
            alt_text=record.alt_text,
            sort_order=int(record.sort_order),
            is_primary=record.is_primary,
            content_type=record.content_type,
            byte_size=int(record.byte_size),
            created_at=record.created_at,
            thumbnail_path=record.thumbnail_path,
        )

    @staticmethod
    def product_to_domain(record: ProductModel) -> Product:
        skus = tuple(CatalogMapper.sku_to_domain(s) for s in record.skus.all())
        images = tuple(CatalogMapper.image_to_domain(img) for img in record.images.all())
        return Product(
            id=record.id,
            store_id=record.store_id,
            category_id=record.category_id,
            category_name=record.category.name,
            category_slug=record.category.slug,
            name=record.name,
            slug=record.slug,
            description=record.description,
            status=ProductStatus(record.status),
            min_price_satang=int(record.min_price_satang),
            skus=skus,
            images=images,
            created_at=record.created_at,
            updated_at=record.updated_at,
            version=int(record.version),
        )
