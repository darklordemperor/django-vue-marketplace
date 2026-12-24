"""URL routing for /api/v1/auth/."""

from django.urls import path

from apps.accounts.presentation.views import (
    AdminPortalAccessProbeAPIView,
    CurrentUserMeAPIView,
    LoginAPIView,
    LogoutAPIView,
    RefreshTokenAPIView,
    RegisterCustomerAPIView,
    SellerPortalAccessProbeAPIView,
    UserShippingAddressDetailAPIView,
    UserShippingAddressListCreateAPIView,
)

urlpatterns = [
    path("register/", RegisterCustomerAPIView.as_view(), name="auth-register"),
    path("login/", LoginAPIView.as_view(), name="auth-login"),
    path("refresh/", RefreshTokenAPIView.as_view(), name="auth-refresh"),
    path("logout/", LogoutAPIView.as_view(), name="auth-logout"),
    path("me/", CurrentUserMeAPIView.as_view(), name="auth-me"),
    path(
        "addresses/",
        UserShippingAddressListCreateAPIView.as_view(),
        name="auth-addresses-list-create",
    ),
    path(
        "addresses/<uuid:address_id>/",
        UserShippingAddressDetailAPIView.as_view(),
        name="auth-addresses-detail",
    ),
    path("access/seller/", SellerPortalAccessProbeAPIView.as_view(), name="auth-access-seller"),
    path("access/admin/", AdminPortalAccessProbeAPIView.as_view(), name="auth-access-admin"),
]
