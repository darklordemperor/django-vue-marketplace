"""URL routing for /api/v1/auth/."""

from django.urls import path

from apps.accounts.presentation.views import (
    AdminPortalAccessProbeAPIView,
    ChangePasswordAPIView,
    CurrentUserMeAPIView,
    LoginAPIView,
    LogoutAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    RefreshTokenAPIView,
    RegisterCustomerAPIView,
    ResendEmailVerificationAPIView,
    SellerPortalAccessProbeAPIView,
    UserShippingAddressDetailAPIView,
    UserShippingAddressListCreateAPIView,
    VerifyEmailAPIView,
)

urlpatterns = [
    path("register/", RegisterCustomerAPIView.as_view(), name="auth-register"),
    path("login/", LoginAPIView.as_view(), name="auth-login"),
    path("refresh/", RefreshTokenAPIView.as_view(), name="auth-refresh"),
    path("logout/", LogoutAPIView.as_view(), name="auth-logout"),
    path("password-reset/", PasswordResetRequestAPIView.as_view(), name="auth-password-reset"),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmAPIView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path("password/change/", ChangePasswordAPIView.as_view(), name="auth-password-change"),
    path("email/verify/", VerifyEmailAPIView.as_view(), name="auth-email-verify"),
    path("email/resend/", ResendEmailVerificationAPIView.as_view(), name="auth-email-resend"),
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
