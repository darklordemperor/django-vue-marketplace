"""Enums for payment settlement and simulated gateway outcomes."""

from enum import StrEnum


class PaymentStatus(StrEnum):
    """Lifecycle states of a payment transaction."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REFUNDED = "refunded"


class MockPaymentOutcome(StrEnum):
    """Deterministic simulation switch for local/test payment confirmation."""

    SUCCEED = "succeed"
    FAIL = "fail"


class PaymentProvider(StrEnum):
    """Who collects the money."""

    MOCK = "mock_gateway"
    STRIPE = "stripe"


class GatewayRefundStatus(StrEnum):
    """Progress of returning money through the payment provider."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
