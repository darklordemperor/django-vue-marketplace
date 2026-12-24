"""URL routing for /api/v1/payments/."""

from django.urls import path

from apps.payments.presentation.views import (
    OrderPaymentHistoryAPIView,
    ProcessMockPaymentAPIView,
    RefundOrderPaymentAPIView,
)

urlpatterns = [
    path("checkout/", ProcessMockPaymentAPIView.as_view(), name="payments-checkout"),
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
