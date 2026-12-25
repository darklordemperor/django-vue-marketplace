"""Request and response serializers for cart endpoints."""

from rest_framework import serializers


class UpsertCartItemRequestSerializer(serializers.Serializer):
    """Input payload for PUT /api/v1/cart/items/."""

    sku_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=0, max_value=99)


class GuestCartLineInputSerializer(serializers.Serializer):
    """Single guest cart item for merge or preview."""

    sku_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=99)


class GuestCartLinesRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/cart/merge/ and /api/v1/cart/preview/."""

    lines = GuestCartLineInputSerializer(many=True)


class CartItemResponseSerializer(serializers.Serializer):
    """Enriched cart item wire DTO."""

    sku_id = serializers.UUIDField(read_only=True)
    product_id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    product_slug = serializers.CharField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    attributes = serializers.DictField(child=serializers.CharField(), read_only=True)
    unit_price_satang = serializers.IntegerField(read_only=True)
    quantity = serializers.IntegerField(read_only=True)
    available_qty = serializers.IntegerField(read_only=True)
    line_total_satang = serializers.IntegerField(read_only=True)
    is_stock_sufficient = serializers.BooleanField(read_only=True)


class CartVendorGroupResponseSerializer(serializers.Serializer):
    """Per-vendor grouped items inside CartViewResponseSerializer."""

    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    subtotal_satang = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    items = CartItemResponseSerializer(many=True, read_only=True)


class CartViewResponseSerializer(serializers.Serializer):
    """Complete enriched cart wire DTO."""

    total_items = serializers.IntegerField(read_only=True)
    subtotal_satang = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    total_satang = serializers.IntegerField(read_only=True)
    vendor_groups = CartVendorGroupResponseSerializer(many=True, read_only=True)
    items = CartItemResponseSerializer(many=True, read_only=True)
