"""URL routing for /api/v1/orders/."""

from django.urls import path

from apps.orders.presentation.views import (
    AdminCouponListCreateAPIView,
    AdminDisputeListAPIView,
    AdminExpireOverdueOrdersAPIView,
    AdminPlatformAnalyticsAPIView,
    AdminResolveDisputeAPIView,
    BuyerCancelOrderAPIView,
    BuyerCancelSubOrderAPIView,
    BuyerConfirmReceiptAPIView,
    BuyerDisputeListAPIView,
    BuyerOpenDisputeAPIView,
    BuyerOrderDetailAPIView,
    BuyerOrderListAPIView,
    BuyerPreviewCouponAPIView,
    CheckoutPlaceOrderAPIView,
    SellerAdvanceFulfillmentAPIView,
    SellerDashboardAnalyticsAPIView,
    SellerDisputeListAPIView,
    SellerRespondDisputeAPIView,
    SellerSubOrderListAPIView,
    SellerSubOrdersCsvExportAPIView,
)

urlpatterns = [
    path("", BuyerOrderListAPIView.as_view(), name="orders-buyer-list"),
    path("checkout/", CheckoutPlaceOrderAPIView.as_view(), name="orders-checkout"),
    path("coupons/preview/", BuyerPreviewCouponAPIView.as_view(), name="orders-coupon-preview"),
    path("<uuid:order_id>/", BuyerOrderDetailAPIView.as_view(), name="orders-buyer-detail"),
    path(
        "<uuid:order_id>/cancel/",
        BuyerCancelOrderAPIView.as_view(),
        name="orders-buyer-cancel",
    ),
    path(
        "<uuid:order_id>/sub-orders/<uuid:sub_order_id>/cancel/",
        BuyerCancelSubOrderAPIView.as_view(),
        name="orders-buyer-cancel-sub-order",
    ),
    path(
        "<uuid:order_id>/sub-orders/<uuid:sub_order_id>/confirm-receipt/",
        BuyerConfirmReceiptAPIView.as_view(),
        name="orders-buyer-confirm-receipt",
    ),
    path(
        "<uuid:order_id>/sub-orders/<uuid:sub_order_id>/dispute/",
        BuyerOpenDisputeAPIView.as_view(),
        name="orders-buyer-open-dispute",
    ),
    path("disputes/", BuyerDisputeListAPIView.as_view(), name="orders-buyer-disputes"),
    path(
        "seller/sub-orders/",
        SellerSubOrderListAPIView.as_view(),
        name="orders-seller-sub-orders",
    ),
    path(
        "seller/exports/sub-orders.csv",
        SellerSubOrdersCsvExportAPIView.as_view(),
        name="orders-seller-export-sub-orders",
    ),
    path(
        "seller/disputes/",
        SellerDisputeListAPIView.as_view(),
        name="orders-seller-disputes",
    ),
    path(
        "seller/disputes/<uuid:dispute_id>/respond/",
        SellerRespondDisputeAPIView.as_view(),
        name="orders-seller-respond-dispute",
    ),
    path(
        "seller/sub-orders/<uuid:sub_order_id>/fulfillment/",
        SellerAdvanceFulfillmentAPIView.as_view(),
        name="orders-seller-fulfillment",
    ),
    path(
        "seller/analytics/",
        SellerDashboardAnalyticsAPIView.as_view(),
        name="orders-seller-analytics",
    ),
    path(
        "admin/analytics/",
        AdminPlatformAnalyticsAPIView.as_view(),
        name="orders-admin-analytics",
    ),
    path(
        "admin/disputes/",
        AdminDisputeListAPIView.as_view(),
        name="orders-admin-disputes",
    ),
    path(
        "admin/disputes/<uuid:dispute_id>/resolve/",
        AdminResolveDisputeAPIView.as_view(),
        name="orders-admin-resolve-dispute",
    ),
    path(
        "admin/coupons/",
        AdminCouponListCreateAPIView.as_view(),
        name="orders-admin-coupons",
    ),
    path(
        "admin/expire-overdue/",
        AdminExpireOverdueOrdersAPIView.as_view(),
        name="orders-admin-expire-overdue",
    ),
]
