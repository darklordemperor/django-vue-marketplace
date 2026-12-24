"""Request and response serializers for seller inventory endpoints."""

from rest_framework import serializers

from apps.inventory.domain.value_objects import StockMovementType


class AdjustStockRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/inventory/seller/skus/<sku_id>/adjust/."""

    delta_qty = serializers.IntegerField(min_value=-100_000, max_value=100_000)
    reason = serializers.CharField(min_length=3, max_length=255)


class StockItemResponseSerializer(serializers.Serializer):
    """Wire representation of a SKU's stock balance."""

    id = serializers.UUIDField(read_only=True)
    sku_id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    available_qty = serializers.IntegerField(read_only=True)
    reserved_qty = serializers.IntegerField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class StockMovementResponseSerializer(serializers.Serializer):
    """Wire representation of an immutable stock ledger movement."""

    id = serializers.UUIDField(read_only=True)
    stock_item_id = serializers.UUIDField(read_only=True)
    sku_id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    movement_type = serializers.ChoiceField(
        choices=[m.value for m in StockMovementType],
        read_only=True,
    )
    delta_qty = serializers.IntegerField(read_only=True)
    balance_after = serializers.IntegerField(read_only=True)
    reason = serializers.CharField(read_only=True)
    actor_user_id = serializers.UUIDField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
