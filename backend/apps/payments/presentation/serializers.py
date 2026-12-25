"""Request and response serializers for payment endpoints."""

from rest_framework import serializers

from apps.payments.domain.value_objects import (
    MockPaymentOutcome,
    PaymentProvider,
    PaymentStatus,
)


class ProcessMockPaymentRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/payments/checkout/."""

    order_id = serializers.UUIDField()
    idempotency_key = serializers.CharField(min_length=6, max_length=120)
    simulate_outcome = serializers.ChoiceField(
        choices=[o.value for o in MockPaymentOutcome],
        default=MockPaymentOutcome.SUCCEED.value,
    )


class PaymentConfigResponseSerializer(serializers.Serializer):
    """Tells the frontend which payment buttons to show."""

    provider = serializers.ChoiceField(choices=[p.value for p in PaymentProvider])


class StartCheckoutRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/payments/checkout-sessions/."""

    order_id = serializers.UUIDField()


class StartCheckoutResponseSerializer(serializers.Serializer):
    """Address of the provider's payment page."""

    redirect_url = serializers.URLField()


class ConfirmCheckoutRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/payments/checkout-sessions/confirm/."""

    checkout_id = serializers.CharField(max_length=255)


class PaymentTransactionResponseSerializer(serializers.Serializer):
    """Wire representation of a PaymentTransaction."""

    id = serializers.UUIDField(read_only=True)
    order_id = serializers.UUIDField(read_only=True)
    buyer_user_id = serializers.UUIDField(read_only=True)
    amount_satang = serializers.IntegerField(read_only=True)
    currency = serializers.CharField(read_only=True)
    provider = serializers.CharField(read_only=True)
    provider_reference = serializers.CharField(read_only=True)
    idempotency_key = serializers.CharField(read_only=True)
    status = serializers.ChoiceField(choices=[s.value for s in PaymentStatus], read_only=True)
    failure_reason = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
