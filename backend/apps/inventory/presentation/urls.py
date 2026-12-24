"""URL routing for /api/v1/inventory/."""

from django.urls import path

from apps.inventory.presentation.views import (
    SellerAdjustStockAPIView,
    SellerSkuMovementHistoryAPIView,
    SellerStockItemListAPIView,
)

urlpatterns = [
    path("seller/items/", SellerStockItemListAPIView.as_view(), name="inventory-seller-items"),
    path(
        "seller/skus/<uuid:sku_id>/adjust/",
        SellerAdjustStockAPIView.as_view(),
        name="inventory-seller-adjust",
    ),
    path(
        "seller/skus/<uuid:sku_id>/movements/",
        SellerSkuMovementHistoryAPIView.as_view(),
        name="inventory-seller-movements",
    ),
]
