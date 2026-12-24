"""URL routing for /api/v1/vendors/."""

from django.urls import path

from apps.vendors.presentation.views import (
    AdminReviewVendorStoreAPIView,
    AdminVendorStoreListAPIView,
    ApplyForVendorStoreAPIView,
    MyVendorStoreAPIView,
    PublicVendorStoreDetailAPIView,
)

urlpatterns = [
    path("apply/", ApplyForVendorStoreAPIView.as_view(), name="vendor-apply"),
    path("me/", MyVendorStoreAPIView.as_view(), name="vendor-me"),
    path(
        "stores/<slug:slug>/",
        PublicVendorStoreDetailAPIView.as_view(),
        name="vendor-public-store-detail",
    ),
    path("admin/stores/", AdminVendorStoreListAPIView.as_view(), name="vendor-admin-list"),
    path(
        "admin/stores/<uuid:store_id>/review/",
        AdminReviewVendorStoreAPIView.as_view(),
        name="vendor-admin-review",
    ),
]
