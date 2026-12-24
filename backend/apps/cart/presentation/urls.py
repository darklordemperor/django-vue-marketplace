"""URL routing for /api/v1/cart/."""

from django.urls import path

from apps.cart.presentation.views import (
    CartDetailClearAPIView,
    CartItemDeleteAPIView,
    CartItemUpsertAPIView,
    CartMergeGuestAPIView,
    GuestCartPreviewAPIView,
)

urlpatterns = [
    path("", CartDetailClearAPIView.as_view(), name="cart-detail-clear"),
    path("items/", CartItemUpsertAPIView.as_view(), name="cart-item-upsert"),
    path("items/<uuid:sku_id>/", CartItemDeleteAPIView.as_view(), name="cart-item-delete"),
    path("merge/", CartMergeGuestAPIView.as_view(), name="cart-merge"),
    path("preview/", GuestCartPreviewAPIView.as_view(), name="cart-guest-preview"),
]
