"""Django ORM discovery bridge for catalog."""

from apps.catalog.infrastructure.persistence.models import (
    CategoryModel,
    FlashSaleCampaignModel,
    FlashSaleItemModel,
    ProductImageModel,
    ProductImportJobModel,
    ProductModel,
    ProductSkuModel,
    WishlistItemModel,
)

__all__ = [
    "CategoryModel",
    "FlashSaleCampaignModel",
    "FlashSaleItemModel",
    "ProductImageModel",
    "ProductImportJobModel",
    "ProductModel",
    "ProductSkuModel",
    "WishlistItemModel",
]
