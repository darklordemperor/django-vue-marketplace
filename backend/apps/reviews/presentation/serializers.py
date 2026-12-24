"""DRF serializers for product review endpoints."""

from rest_framework import serializers


class CreateProductReviewRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/reviews/products/<product_id>/."""

    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(min_length=2, max_length=140)
    comment = serializers.CharField(min_length=5, max_length=2000)


class ProductReviewResponseSerializer(serializers.Serializer):
    """Wire representation of a single verified buyer review."""

    id = serializers.UUIDField(read_only=True)
    product_id = serializers.UUIDField(read_only=True)
    buyer_user_id = serializers.UUIDField(read_only=True)
    buyer_name = serializers.CharField(read_only=True)
    sub_order_id = serializers.UUIDField(read_only=True)
    rating = serializers.IntegerField(read_only=True)
    title = serializers.CharField(read_only=True)
    comment = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class ProductReviewsOverviewResponseSerializer(serializers.Serializer):
    """Aggregated rating stats and reviews list for a product."""

    product_id = serializers.UUIDField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    reviews = ProductReviewResponseSerializer(many=True, read_only=True)
