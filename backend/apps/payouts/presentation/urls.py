"""URL routing for /api/v1/payouts/."""

from django.urls import path

from apps.payouts.presentation.views import (
    AdminPayoutRequestListAPIView,
    AdminReviewPayoutRequestAPIView,
    SellerCreatePayoutRequestAPIView,
    SellerWalletAPIView,
)

urlpatterns = [
    path("seller/wallet/", SellerWalletAPIView.as_view(), name="payouts-seller-wallet"),
    path(
        "seller/requests/",
        SellerCreatePayoutRequestAPIView.as_view(),
        name="payouts-seller-request-create",
    ),
    path(
        "admin/requests/",
        AdminPayoutRequestListAPIView.as_view(),
        name="payouts-admin-requests",
    ),
    path(
        "admin/requests/<uuid:request_id>/review/",
        AdminReviewPayoutRequestAPIView.as_view(),
        name="payouts-admin-review",
    ),
]
