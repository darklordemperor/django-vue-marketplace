"""PostgreSQL 18 ORM models for categories, products, and JSONB product_skus."""

from django.contrib.postgres.indexes import GinIndex
from django.db import models

from apps.catalog.domain.value_objects import ProductStatus
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class CategoryModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 categories table."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "categories"
        ordering = ("name",)

    def __str__(self) -> str:
        return str(self.name)


class ProductModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 products table with composite skip-scan indexes."""

    STATUS_CHOICES = [
        (ProductStatus.DRAFT.value, "Draft"),
        (ProductStatus.ACTIVE.value, "Active"),
        (ProductStatus.ARCHIVED.value, "Archived"),
    ]

    store_id = models.UUIDField()
    category = models.ForeignKey(
        CategoryModel,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=ProductStatus.DRAFT.value,
    )
    min_price_satang = models.BigIntegerField()
    version = models.PositiveIntegerField(default=1, db_default=1)

    class Meta:
        db_table = "products"
        indexes = [
            models.Index(
                fields=["status", "created_at"],
                name="idx_products_status_created",
            ),
            models.Index(
                fields=["store_id", "created_at"],
                name="idx_products_store_created",
            ),
            models.Index(
                fields=["status", "min_price_satang"],
                name="idx_products_status_price",
            ),
            GinIndex(
                fields=["name"],
                name="idx_products_name_trgm",
                opclasses=["gin_trgm_ops"],
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(min_price_satang__gt=0),
                name="products_min_price_positive_check",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[
                        ProductStatus.DRAFT.value,
                        ProductStatus.ACTIVE.value,
                        ProductStatus.ARCHIVED.value,
                    ]
                ),
                name="products_status_valid_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"


class ProductSkuModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 product_skus table with JSONB attributes and GIN jsonb_path_ops index."""

    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name="skus",
    )
    sku_code = models.CharField(max_length=64, unique=True)
    price_satang = models.BigIntegerField()
    attributes = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "product_skus"
        ordering = ("price_satang", "sku_code")
        indexes = [
            GinIndex(
                fields=["attributes"],
                name="idx_skus_attributes_gin",
                opclasses=["jsonb_path_ops"],
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price_satang__gt=0),
                name="product_skus_price_positive_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sku_code} ({self.price_satang} satang)"


class ProductImageModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 product_images gallery table."""

    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name="images",
    )
    file_path = models.CharField(max_length=500)
    thumbnail_path = models.CharField(max_length=500, blank=True, default="", db_default="")
    alt_text = models.CharField(max_length=200, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)
    content_type = models.CharField(max_length=64)
    byte_size = models.PositiveIntegerField()

    class Meta:
        db_table = "product_images"
        ordering = ("-is_primary", "sort_order", "created_at")
        indexes = [
            models.Index(
                fields=["product", "sort_order"],
                name="idx_product_images_prod_sort",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(byte_size__gt=0),
                name="product_images_size_positive_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product_id} -> {self.file_path}"


class WishlistItemModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 wishlist_items table with optional back-in-stock alert flag."""

    user_id = models.UUIDField()
    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name="wishlist_entries",
    )
    notify_back_in_stock = models.BooleanField(default=False)

    class Meta:
        db_table = "wishlist_items"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["user_id", "created_at"],
                name="idx_wishlist_user_created",
            ),
            models.Index(
                fields=["product", "notify_back_in_stock"],
                name="idx_wishlist_prod_notify",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user_id", "product"],
                name="wishlist_items_user_product_uniq",
            ),
        ]


class ProductImportJobModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 product_import_jobs tracking seller bulk CSV imports."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    store_id = models.UUIDField()
    actor_user_id = models.UUIDField()
    filename = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    total_rows = models.PositiveIntegerField(default=0)
    imported_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    row_errors = models.JSONField(default=list, blank=True)
    # Kept until the job finishes so an interrupted import can continue
    source_csv = models.TextField(blank=True, default="")

    class Meta:
        db_table = "product_import_jobs"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["store_id", "created_at"], name="idx_import_jobs_store_dt"),
        ]


class FlashSaleCampaignModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 flash_sale_campaigns time-windowed promo container."""

    name = models.CharField(max_length=160)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "flash_sale_campaigns"
        ordering = ("-starts_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="flash_sale_window_valid_check",
            ),
        ]


class FlashSaleItemModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 flash_sale_items linking a SKU to a limited-quota promo price."""

    campaign = models.ForeignKey(
        FlashSaleCampaignModel,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        ProductModel,
        on_delete=models.CASCADE,
        related_name="flash_sale_items",
    )
    sku = models.ForeignKey(
        ProductSkuModel,
        on_delete=models.CASCADE,
        related_name="flash_sale_items",
    )
    original_price_satang = models.BigIntegerField()
    sale_price_satang = models.BigIntegerField()
    quota_limit = models.PositiveIntegerField(default=20)
    sold_count = models.PositiveIntegerField(default=0)
    per_user_limit = models.PositiveIntegerField(default=2)

    class Meta:
        db_table = "flash_sale_items"
        ordering = ("sale_price_satang",)
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "sku"],
                name="flash_sale_items_campaign_sku_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(sale_price_satang__gt=0),
                name="flash_sale_price_positive_check",
            ),
            models.CheckConstraint(
                condition=models.Q(sold_count__lte=models.F("quota_limit")),
                name="flash_sale_sold_within_quota_check",
            ),
        ]
