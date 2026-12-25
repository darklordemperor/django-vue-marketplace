"""Request and response serializers for catalog endpoints."""

from rest_framework import serializers

from apps.catalog.domain.value_objects import ProductStatus


class CreateCategoryRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/catalog/admin/categories/."""

    name = serializers.CharField(min_length=2, max_length=120)
    slug = serializers.CharField(required=False, allow_blank=True, max_length=120)
    description = serializers.CharField(
        required=False, allow_blank=True, max_length=1000, default=""
    )


class CategoryResponseSerializer(serializers.Serializer):
    """Wire representation of a Category."""

    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class CreateSkuInputSerializer(serializers.Serializer):
    """Nested SKU variant input inside CreateProductRequestSerializer."""

    sku_code = serializers.CharField(min_length=3, max_length=64)
    price_satang = serializers.IntegerField(min_value=1)
    initial_stock = serializers.IntegerField(min_value=0, default=0)
    attributes = serializers.DictField(
        child=serializers.CharField(max_length=120),
        required=False,
        default=dict,
    )


class CreateProductRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/catalog/seller/products/."""

    category_id = serializers.UUIDField()
    name = serializers.CharField(min_length=3, max_length=200)
    slug = serializers.CharField(required=False, allow_blank=True, max_length=140)
    description = serializers.CharField(
        required=False, allow_blank=True, max_length=5000, default=""
    )
    publish_immediately = serializers.BooleanField(default=True)
    skus = CreateSkuInputSerializer(many=True, allow_empty=False)


class UpdateProductStatusRequestSerializer(serializers.Serializer):
    """Input payload for PATCH /api/v1/catalog/seller/products/<product_id>/status/."""

    status = serializers.ChoiceField(choices=[s.value for s in ProductStatus])


class EditSkuPriceSerializer(serializers.Serializer):
    """New price for one existing SKU variant."""

    id = serializers.UUIDField()
    price_satang = serializers.IntegerField(min_value=1)


class EditProductRequestSerializer(serializers.Serializer):
    """Input payload for PATCH /api/v1/catalog/seller/products/<product_id>/."""

    version = serializers.IntegerField(
        min_value=1, help_text="The version you read. 409 when the product changed since."
    )
    name = serializers.CharField(required=False, min_length=3, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, max_length=5000)
    category_id = serializers.UUIDField(required=False)
    skus = EditSkuPriceSerializer(many=True, required=False)


class ProductSkuResponseSerializer(serializers.Serializer):
    """Wire representation of a SKU variant with JSONB attributes and stock."""

    id = serializers.UUIDField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    price_satang = serializers.IntegerField(read_only=True)
    attributes = serializers.DictField(child=serializers.CharField(), read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    available_qty = serializers.IntegerField(read_only=True)


class ProductImageUploadRequestSerializer(serializers.Serializer):
    """Multipart upload payload for POST /api/v1/catalog/seller/products/<id>/images/."""

    image = serializers.FileField()
    thumbnail = serializers.FileField(
        required=False,
        help_text="A smaller copy (at most 300 KB) for product lists.",
    )
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=200, default="")
    is_primary = serializers.BooleanField(required=False, default=False)


class ProductImageResponseSerializer(serializers.Serializer):
    """Wire representation of a product gallery image."""

    id = serializers.UUIDField(read_only=True)
    url = serializers.CharField(read_only=True)
    thumbnail_url = serializers.CharField(read_only=True)
    alt_text = serializers.CharField(read_only=True)
    sort_order = serializers.IntegerField(read_only=True)
    is_primary = serializers.BooleanField(read_only=True)
    content_type = serializers.CharField(read_only=True)
    byte_size = serializers.IntegerField(read_only=True)


class AttributeFacetResponseSerializer(serializers.Serializer):
    """Wire representation of a single JSONB attribute facet."""

    key = serializers.CharField(read_only=True)
    values = serializers.ListField(child=serializers.CharField(), read_only=True)


class CatalogFacetsResponseSerializer(serializers.Serializer):
    """Wire representation of GET /api/v1/catalog/facets/."""

    min_price_satang = serializers.IntegerField(read_only=True)
    max_price_satang = serializers.IntegerField(read_only=True)
    attributes = AttributeFacetResponseSerializer(many=True, read_only=True)


class ProductSummaryResponseSerializer(serializers.Serializer):
    """Compact wire representation for catalog cards."""

    id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    store_slug = serializers.CharField(read_only=True)
    category_id = serializers.UUIDField(read_only=True)
    category_name = serializers.CharField(read_only=True)
    category_slug = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    status = serializers.ChoiceField(choices=[s.value for s in ProductStatus], read_only=True)
    min_price_satang = serializers.IntegerField(read_only=True)
    sku_count = serializers.IntegerField(read_only=True)
    total_available_qty = serializers.IntegerField(read_only=True)
    primary_image_url = serializers.CharField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)


class PagedProductSummaryResponseSerializer(serializers.Serializer):
    """Paginated catalog envelope."""

    items = ProductSummaryResponseSerializer(many=True, read_only=True)
    total_count = serializers.IntegerField(read_only=True)
    page = serializers.IntegerField(read_only=True)
    page_size = serializers.IntegerField(read_only=True)
    total_pages = serializers.IntegerField(read_only=True)


class CursorProductSummaryResponseSerializer(serializers.Serializer):
    """UUIDv7 keyset/cursor paginated catalog envelope."""

    items = ProductSummaryResponseSerializer(many=True, read_only=True)
    next_cursor = serializers.CharField(read_only=True, allow_null=True)
    has_more = serializers.BooleanField(read_only=True)
    page_size = serializers.IntegerField(read_only=True)


class ProductDetailResponseSerializer(serializers.Serializer):
    """Full product detail wire representation."""

    id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    store_slug = serializers.CharField(read_only=True)
    category_id = serializers.UUIDField(read_only=True)
    category_name = serializers.CharField(read_only=True)
    category_slug = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    status = serializers.ChoiceField(choices=[s.value for s in ProductStatus], read_only=True)
    min_price_satang = serializers.IntegerField(read_only=True)
    skus = ProductSkuResponseSerializer(many=True, read_only=True)
    images = ProductImageResponseSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    version = serializers.IntegerField(read_only=True)


class AutocompleteSuggestionResponseSerializer(serializers.Serializer):
    """Wire representation of a ranked search autocomplete suggestion."""

    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    category_name = serializers.CharField(read_only=True)
    min_price_satang = serializers.IntegerField(read_only=True)


class UpsertWishlistRequestSerializer(serializers.Serializer):
    """Optional alert preference when saving a product to buyer wishlist."""

    notify_back_in_stock = serializers.BooleanField(required=False, default=False)


class WishlistToggleResponseSerializer(serializers.Serializer):
    """Wire representation after adding/updating a wishlist entry."""

    id = serializers.UUIDField(read_only=True)
    product_id = serializers.UUIDField(read_only=True)
    notify_back_in_stock = serializers.BooleanField(read_only=True)


class WishlistEntryResponseSerializer(serializers.Serializer):
    """Wire representation of an enriched buyer wishlist item."""

    id = serializers.UUIDField(read_only=True)
    product_id = serializers.UUIDField(read_only=True)
    notify_back_in_stock = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    product = ProductSummaryResponseSerializer(read_only=True)


class CsvRowErrorResponseSerializer(serializers.Serializer):  # type: ignore[type-arg]
    row_number = serializers.IntegerField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    error = serializers.CharField(read_only=True)


class ProductImportJobResponseSerializer(serializers.Serializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(read_only=True)
    filename = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    total_rows = serializers.IntegerField(read_only=True)
    imported_count = serializers.IntegerField(read_only=True)
    failed_count = serializers.IntegerField(read_only=True)
    row_errors = CsvRowErrorResponseSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class SellerCsvImportRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    file = serializers.FileField(required=False)
    filename = serializers.CharField(required=False, default="seller-import.csv", max_length=255)
    csv_text = serializers.CharField(required=False, allow_blank=True, default="")


class FlashSaleItemResponseSerializer(serializers.Serializer):  # type: ignore[type-arg]
    id = serializers.UUIDField(read_only=True)
    campaign_id = serializers.UUIDField(read_only=True)
    campaign_name = serializers.CharField(read_only=True)
    product_id = serializers.UUIDField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    product_slug = serializers.CharField(read_only=True)
    sku_id = serializers.UUIDField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    original_price_satang = serializers.IntegerField(read_only=True)
    sale_price_satang = serializers.IntegerField(read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)
    quota_limit = serializers.IntegerField(read_only=True)
    sold_count = serializers.IntegerField(read_only=True)
    remaining_quota = serializers.IntegerField(read_only=True)
    per_user_limit = serializers.IntegerField(read_only=True)
    starts_at = serializers.DateTimeField(read_only=True)
    ends_at = serializers.DateTimeField(read_only=True)


class CreateFlashSaleItemInputSerializer(serializers.Serializer):  # type: ignore[type-arg]
    sku_id = serializers.UUIDField()
    sale_price_satang = serializers.IntegerField(min_value=1)
    quota_limit = serializers.IntegerField(min_value=1, max_value=100000)
    per_user_limit = serializers.IntegerField(min_value=1, max_value=100, default=2)


class CreateFlashSaleCampaignRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    name = serializers.CharField(min_length=2, max_length=160)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    items = CreateFlashSaleItemInputSerializer(many=True, min_length=1)
