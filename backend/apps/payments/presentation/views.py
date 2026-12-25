"""DRF APIViews for idempotent mock payment confirmation and order refunds."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.domain.value_objects import UserRole
from apps.accounts.presentation.permissions import IsCustomer
from apps.payments.application.dto import (
    ProcessMockPaymentCommand,
    RefundOrderPaymentCommand,
)
from apps.payments.container import PaymentsContainer
from apps.payments.domain.value_objects import MockPaymentOutcome
from apps.payments.presentation.serializers import (
    ConfirmCheckoutRequestSerializer,
    PaymentConfigResponseSerializer,
    PaymentTransactionResponseSerializer,
    ProcessMockPaymentRequestSerializer,
    StartCheckoutRequestSerializer,
    StartCheckoutResponseSerializer,
)


class ProcessMockPaymentAPIView(APIView):
    """POST /api/v1/payments/checkout/ — Settle or simulate failure idempotently."""

    permission_classes = [IsAuthenticated, IsCustomer]
    throttle_scope = "payment"

    @extend_schema(
        tags=["Payments"],
        summary="Process an idempotent mock payment (succeeds or simulates decline)",
        request=ProcessMockPaymentRequestSerializer,
        responses={200: PaymentTransactionResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = ProcessMockPaymentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = ProcessMockPaymentCommand(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=serializer.validated_data["order_id"],
            idempotency_key=serializer.validated_data["idempotency_key"],
            simulate_outcome=MockPaymentOutcome(
                serializer.validated_data.get(
                    "simulate_outcome", MockPaymentOutcome.SUCCEED.value
                )
            ),
        )
        tx = PaymentsContainer.process_mock_payment_use_case().execute(cmd)
        return Response(
            PaymentTransactionResponseSerializer(tx).data,
            status=status.HTTP_200_OK,
        )


class PaymentConfigAPIView(APIView):
    """GET /api/v1/payments/config/ — Which payment provider is in use."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Payments"],
        summary="Which payment provider this installation uses",
        responses={200: PaymentConfigResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response({"provider": PaymentsContainer.payment_provider().value})


class StartCheckoutAPIView(APIView):
    """POST /api/v1/payments/checkout-sessions/ — Open the provider's payment page."""

    permission_classes = [IsAuthenticated, IsCustomer]
    throttle_scope = "payment"

    @extend_schema(
        tags=["Payments"],
        summary="Open the payment provider's hosted page for an unpaid order",
        request=StartCheckoutRequestSerializer,
        responses={200: StartCheckoutResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = StartCheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        redirect_url = PaymentsContainer.start_gateway_checkout_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=serializer.validated_data["order_id"],
        )
        return Response({"redirect_url": redirect_url})


class ConfirmCheckoutAPIView(APIView):
    """POST /api/v1/payments/checkout-sessions/confirm/ — Buyer is back from the payment page."""

    permission_classes = [IsAuthenticated, IsCustomer]
    throttle_scope = "payment"

    @extend_schema(
        tags=["Payments"],
        summary="Ask the provider whether a checkout was paid and update the order",
        request=ConfirmCheckoutRequestSerializer,
        responses={204: None},
    )
    def post(self, request: Request) -> Response:
        serializer = ConfirmCheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PaymentsContainer.record_gateway_payment_use_case().from_return_page(
            buyer_user_id=UUID(str(request.user.pk)),
            checkout_id=serializer.validated_data["checkout_id"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class StripeWebhookAPIView(APIView):
    """POST /api/v1/payments/webhooks/stripe/ — Signed events sent by Stripe."""

    # Stripe proves who it is with the signature, not with a login
    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(exclude=True)
    def post(self, request: Request) -> Response:
        PaymentsContainer.record_gateway_payment_use_case().from_webhook(
            payload=request.body,
            signature=request.headers.get("Stripe-Signature", ""),
        )
        return Response(status=status.HTTP_200_OK)


class OrderPaymentHistoryAPIView(APIView):
    """GET /api/v1/payments/orders/<order_id>/ — List payment attempts for an order."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Payments"],
        summary="List payment transaction history for an owned buyer order",
        responses={200: PaymentTransactionResponseSerializer(many=True)},
    )
    def get(self, request: Request, order_id: UUID) -> Response:
        txs = PaymentsContainer.list_order_payments_query().execute(
            order_id=order_id,
            buyer_user_id=UUID(str(request.user.pk)),
        )
        return Response(
            PaymentTransactionResponseSerializer(txs, many=True).data,
            status=status.HTTP_200_OK,
        )


class RefundOrderPaymentAPIView(APIView):
    """POST /api/v1/payments/orders/<order_id>/refund/ — Refund paid order & restock."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Payments"],
        summary="Refund a paid order before delivery and restock SKU inventory",
        request=None,
        responses={200: PaymentTransactionResponseSerializer},
    )
    def post(self, request: Request, order_id: UUID) -> Response:
        actor_role = getattr(request.user, "role", None)
        is_admin = actor_role == UserRole.ADMIN.value
        cmd = RefundOrderPaymentCommand(
            actor_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
            enforce_buyer_ownership=not is_admin,
        )
        refunded = PaymentsContainer.refund_order_payment_use_case().execute(cmd)
        return Response(
            PaymentTransactionResponseSerializer(refunded).data,
            status=status.HTTP_200_OK,
        )
