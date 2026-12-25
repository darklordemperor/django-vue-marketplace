"""URL routing for /api/v1/payments/."""

from django.urls import path

from apps.payments.presentation.views import (
    ConfirmCheckoutAPIView,
    OrderPaymentHistoryAPIView,
    PaymentConfigAPIView,
    ProcessMockPaymentAPIView,
    RefundOrderPaymentAPIView,
    StartCheckoutAPIView,
    StripeWebhookAPIView,
)

urlpatterns = [
    path("checkout/", ProcessMockPaymentAPIView.as_view(), name="payments-checkout"),
    path("config/", PaymentConfigAPIView.as_view(), name="payments-config"),
    path("checkout-sessions/", StartCheckoutAPIView.as_view(), name="payments-start-checkout"),
    path(
        "checkout-sessions/confirm/",
        ConfirmCheckoutAPIView.as_view(),
        name="payments-confirm-checkout",
    ),
    path("webhooks/stripe/", StripeWebhookAPIView.as_view(), name="payments-stripe-webhook"),
    path(
        "orders/<uuid:order_id>/",
        OrderPaymentHistoryAPIView.as_view(),
        name="payments-order-history",
    ),
    path(
        "orders/<uuid:order_id>/refund/",
        RefundOrderPaymentAPIView.as_view(),
        name="payments-order-refund",
    ),
]
