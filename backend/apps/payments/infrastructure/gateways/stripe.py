"""Stripe Checkout adapter over Stripe's HTTPS API (test mode only)."""

import hashlib
import hmac
import json
import time
from datetime import timedelta
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from uuid import UUID

from apps.payments.application.ports import GatewayCheckout, OrderPaymentSnapshot
from apps.payments.domain.exceptions import InvalidWebhookError, PaymentGatewayError
from apps.payments.domain.value_objects import PaymentProvider
from shared_kernel.domain.exceptions import ValidationDomainError

API_VERSION = "2026-12-16.endive"
MIN_AMOUNT_SATANG = 1_000  # Stripe's minimum charge is 10 THB
WEBHOOK_TOLERANCE_SECONDS = 300
# Stripe keeps a page open for at least 30 minutes. Counted from the order's own deadline, not
# from now, so that asking twice sends identical requests and returns the same page
PAGE_OPEN_AFTER_RESERVATION = timedelta(minutes=35)
PAID_EVENTS = {"checkout.session.completed", "checkout.session.async_payment_succeeded"}


class StripeCheckoutGateway:
    """PaymentGatewayPort using Stripe's hosted payment page."""

    name = PaymentProvider.STRIPE.value

    def __init__(
        self, *, secret_key: str, webhook_secret: str, api_base: str, frontend_base_url: str
    ) -> None:
        self._secret_key = secret_key
        self._webhook_secret = webhook_secret
        self._api_base = api_base
        self._frontend_base_url = frontend_base_url

    def create_checkout(self, order: OrderPaymentSnapshot) -> str:
        if order.total_satang < MIN_AMOUNT_SATANG:
            raise ValidationDomainError("Card payments need an order total of at least 10 THB.")
        order_page = f"{self._frontend_base_url}/orders/{order.order_id}"
        expires_at = order.reservation_expires_at + PAGE_OPEN_AFTER_RESERVATION
        session = self._call(
            "POST",
            "/v1/checkout/sessions",
            form={
                "mode": "payment",
                "allowed_payment_method_types[0]": "card",
                "client_reference_id": str(order.order_id),
                "line_items[0][quantity]": "1",
                "line_items[0][price_data][currency]": order.currency.lower(),
                "line_items[0][price_data][unit_amount]": str(order.total_satang),
                "line_items[0][price_data][product_data][name]": f"Order {order.order_number}",
                "expires_at": str(int(expires_at.timestamp())),
                "success_url": f"{order_page}?checkout_id={{CHECKOUT_SESSION_ID}}",
                "cancel_url": order_page,
            },
            idempotency_key=f"checkout:{order.order_id}:{order.total_satang}",
        )
        return str(session["url"])

    def fetch_checkout(self, checkout_id: str) -> GatewayCheckout | None:
        try:
            session = self._call("GET", f"/v1/checkout/sessions/{quote(checkout_id, safe='')}")
        except PaymentGatewayError as exc:
            if exc.is_retryable:
                raise
            return None
        return _to_checkout(session)

    def read_webhook(self, *, payload: bytes, signature: str) -> GatewayCheckout | None:
        self._verify_signature(payload, signature)
        event = json.loads(payload)
        if event.get("type") not in PAID_EVENTS or event.get("livemode"):
            return None
        return _to_checkout(event["data"]["object"])

    def refund(self, *, payment_reference: str, amount_satang: int, idempotency_key: str) -> str:
        refund = self._call(
            "POST",
            "/v1/refunds",
            form={"payment_intent": payment_reference, "amount": str(amount_satang)},
            idempotency_key=idempotency_key,
        )
        if refund.get("status") in {"failed", "canceled"}:
            raise PaymentGatewayError(f"Refund {refund['id']} failed", is_retryable=False)
        return str(refund["id"])

    def _verify_signature(self, payload: bytes, header: str) -> None:
        entries = [part.partition("=") for part in header.split(",")]
        timestamp = next((value for key, _, value in entries if key.strip() == "t"), "")
        signatures = [value for key, _, value in entries if key.strip() == "v1"]
        # Without a secret anyone could compute a matching signature
        if not self._webhook_secret or not timestamp.isdecimal():
            raise InvalidWebhookError()
        expected = hmac.new(
            self._webhook_secret.encode(), timestamp.encode() + b"." + payload, hashlib.sha256
        ).hexdigest()
        is_signed = any(hmac.compare_digest(expected.encode(), s.encode()) for s in signatures)
        if not is_signed or abs(time.time() - int(timestamp)) > WEBHOOK_TOLERANCE_SECONDS:
            raise InvalidWebhookError()

    def _call(
        self,
        method: str,
        path: str,
        *,
        form: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        request = Request(  # noqa: S310 - the address comes from settings, never from a user
            f"{self._api_base}{path}",
            method=method,
            data=urlencode(form).encode() if form is not None else None,
            headers={
                "Authorization": f"Bearer {self._secret_key}",
                "Stripe-Version": API_VERSION,
            },
        )
        if idempotency_key is not None:
            request.add_header("Idempotency-Key", idempotency_key)
        try:
            with urlopen(request, timeout=15) as response:  # noqa: S310
                body: dict[str, Any] = json.load(response)
                return body
        except HTTPError as exc:
            is_retryable = exc.code in {409, 429} or exc.code >= 500
            raise PaymentGatewayError(_describe(exc), is_retryable=is_retryable) from exc
        except (URLError, TimeoutError, ConnectionError, ValueError) as exc:
            raise PaymentGatewayError(type(exc).__name__, is_retryable=True) from exc


def _to_checkout(session: dict[str, Any]) -> GatewayCheckout | None:
    try:
        order_id = UUID(str(session.get("client_reference_id")))
    except ValueError:
        # Not created by this shop
        return None
    return GatewayCheckout(
        order_id=order_id,
        payment_reference=str(session.get("payment_intent") or ""),
        amount_satang=int(session.get("amount_total") or 0),
        currency=str(session.get("currency") or "").upper(),
        is_paid=session.get("payment_status") == "paid",
    )


def _describe(exc: HTTPError) -> str:
    try:
        error = json.load(exc)["error"]
        return f"HTTP {exc.code}: {error.get('code') or error.get('type')}"
    except (ValueError, KeyError, TypeError, AttributeError):
        return f"HTTP {exc.code}"
