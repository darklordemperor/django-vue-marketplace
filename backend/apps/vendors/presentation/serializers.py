"""Request and response serializers for vendor store endpoints."""

from rest_framework import serializers

from apps.vendors.domain.value_objects import (
    MAX_SHIPPING_FEE_SATANG,
    VendorReviewAction,
    VendorStatus,
)

MAX_FREE_SHIPPING_FROM_SATANG = 100_000_000


class ApplyForVendorRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/vendors/apply/."""

    store_name = serializers.CharField(min_length=3, max_length=120)
    slug = serializers.CharField(required=False, allow_blank=True, max_length=120)
    description = serializers.CharField(
        required=False, allow_blank=True, max_length=2000, default=""
    )


class EditVendorStoreRequestSerializer(serializers.Serializer):
    """Input payload for PUT /api/v1/vendors/me/."""

    store_name = serializers.CharField(min_length=3, max_length=120)
    description = serializers.CharField(allow_blank=True, max_length=2000)
    shipping_fee_satang = serializers.IntegerField(
        min_value=0, max_value=MAX_SHIPPING_FEE_SATANG
    )
    free_shipping_from_satang = serializers.IntegerField(
        min_value=1,
        max_value=MAX_FREE_SHIPPING_FROM_SATANG,
        allow_null=True,
        help_text="Orders of at least this much ship for free. Null: the fee always applies.",
    )


class ReviewVendorRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/vendors/admin/stores/<id>/review/."""

    action = serializers.ChoiceField(choices=[a.value for a in VendorReviewAction])
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")


class VendorStoreResponseSerializer(serializers.Serializer):
    """Wire representation of a VendorStore."""

    id = serializers.UUIDField(read_only=True)
    owner_user_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    status = serializers.ChoiceField(choices=[s.value for s in VendorStatus], read_only=True)
    rejection_reason = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    free_shipping_from_satang = serializers.IntegerField(read_only=True, allow_null=True)


class PublicVendorStoreResponseSerializer(serializers.Serializer):
    """Public storefront representation for GET /api/v1/vendors/stores/<slug>/."""

    id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    active_product_count = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    free_shipping_from_satang = serializers.IntegerField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)
