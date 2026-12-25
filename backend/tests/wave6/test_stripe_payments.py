"""Stripe Checkout: paying, webhooks, late payments, and refunds sent by the worker."""

import threading
from collections.abc import Iterator
from datetime import timedelta
from io import StringIO
from typing import Any
from uuid import UUID

import pytest
from django.core.management import call_command
from django.utils import timezone
from pytest_django import DjangoCaptureOnCommitCallbacks, Settings
from rest_framework.test import APIClient

from apps.orders.container import OrdersContainer
from apps.payments.infrastructure.persistence.models import GatewayRefundModel
from apps.payments.tasks import retry_unsent_refunds_task
from tests.wave6.conftest import Market
from tests.wave6.fake_stripe import (
    SECRET_KEY,
    WEBHOOK_SECRET,
    StripeState,
    signed_event,
    start_fake_stripe,
)

SESSIONS = "/api/v1/payments/checkout-sessions/"


@pytest.fixture
def stripe(settings: Settings) -> Iterator[StripeState]:
    server, state = start_fake_stripe()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    settings.PAYMENT_PROVIDER = "stripe"
    settings.STRIPE_SECRET_KEY = SECRET_KEY
    settings.STRIPE_WEBHOOK_SECRET = WEBHOOK_SECRET
    settings.STRIPE_API_BASE = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()
    server.server_close()


def _open_page(market: Market, order: dict[str, Any]) -> str:
    res = market.buyer.post(SESSIONS, {"order_id": order["id"]}, format="json")
    assert res.status_code == 200, res.content
    return str(res.json()["redirect_url"]).rpartition("/")[2]


def _webhook(payload: bytes, signature: str) -> int:
    res = APIClient().post(
        "/api/v1/payments/webhooks/stripe/",
        payload,
        content_type="application/json",
        headers={"Stripe-Signature": signature},
    )
    return int(res.status_code)


def _pay(market: Market, stripe: StripeState, order: dict[str, Any]) -> dict[str, Any]:
    session = stripe.pay(_open_page(market, order))
    assert _webhook(*signed_event(session)) == 200
    return session


def test_webhook_marks_the_order_paid_once(market: Market, stripe: StripeState) -> None:
    order = market.place_order({"alpha": 1})
    session = _pay(market, stripe, order)

    assert _webhook(*signed_event(session)) == 200
    confirm = market.buyer.post(
        f"{SESSIONS}confirm/", {"checkout_id": session["id"]}, format="json"
    )
    assert confirm.status_code == 204

    assert market.get_order(order["id"])["status"] == "paid"
    (payment,) = market.payments(order["id"])
    assert (payment["status"], payment["provider"]) == ("succeeded", "stripe")
    assert payment["amount_satang"] == order["total_satang"]
    assert market.stock("alpha") == (9, 0)


def test_returning_buyer_is_confirmed_without_a_webhook(
    market: Market, stripe: StripeState
) -> None:
    order = market.place_order({"alpha": 1})
    session_id = _open_page(market, order)
    body = {"checkout_id": session_id}

    assert market.buyer.post(f"{SESSIONS}confirm/", body, format="json").status_code == 204
    assert market.get_order(order["id"])["status"] == "pending_payment"

    stripe.pay(session_id)
    assert market.sellers["beta"].post(
        f"{SESSIONS}confirm/", body, format="json"
    ).status_code in {403, 404}
    assert market.get_order(order["id"])["status"] == "pending_payment"
    assert market.buyer.post(f"{SESSIONS}confirm/", body, format="json").status_code == 204
    assert market.get_order(order["id"])["status"] == "paid"
    unknown = market.buyer.post(f"{SESSIONS}confirm/", {"checkout_id": "nope"}, format="json")
    assert unknown.status_code == 404


def test_clicking_pay_twice_opens_the_same_page(market: Market, stripe: StripeState) -> None:
    order = market.place_order({"alpha": 1})
    assert _open_page(market, order) == _open_page(market, order)
    assert len(stripe.sessions) == 1


def test_forged_and_replayed_webhooks_are_refused(
    market: Market, stripe: StripeState, settings: Settings
) -> None:
    order = market.place_order({"alpha": 1})
    session = stripe.pay(_open_page(market, order))
    payload, signature = signed_event(session)

    assert _webhook(payload, "") == 400
    assert _webhook(payload + b" ", signature) == 400
    assert _webhook(*signed_event(session, secret="whsec_wrong")) == 400
    assert _webhook(*signed_event(session, age_seconds=600)) == 400
    settings.STRIPE_WEBHOOK_SECRET = ""
    assert _webhook(*signed_event(session, secret="")) == 400
    assert market.get_order(order["id"])["status"] == "pending_payment"


def test_payment_after_the_order_expired_is_sent_back(
    market: Market,
    stripe: StripeState,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    order = market.place_order({"alpha": 1})
    session_id = _open_page(market, order)
    OrdersContainer.expire_overdue_orders_use_case().execute(
        reference_time=timezone.now() + timedelta(minutes=16)
    )
    assert market.get_order(order["id"])["status"] == "cancelled"

    session = stripe.pay(session_id)
    with django_capture_on_commit_callbacks(execute=True):
        assert _webhook(*signed_event(session)) == 200
        assert _webhook(*signed_event(session)) == 200

    assert stripe.refunds == [
        {"payment_intent": session["payment_intent"], "amount": str(order["total_satang"])}
    ]
    assert market.get_order(order["id"])["status"] == "cancelled"
    assert market.stock("alpha") == (10, 0)
    (payment,) = market.payments(order["id"])
    assert payment["status"] == "failed"
    assert "being returned" in payment["failure_reason"]


def test_payment_of_an_outdated_total_is_sent_back_and_the_order_can_still_be_paid(
    market: Market,
    stripe: StripeState,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    old_page = _open_page(market, order)
    market.cancel_store(order, "beta")

    with django_capture_on_commit_callbacks(execute=True):
        assert _webhook(*signed_event(stripe.pay(old_page))) == 200
    assert [r["amount"] for r in stripe.refunds] == ["140000"]

    _pay(market, stripe, order)
    paid = market.get_order(order["id"])
    assert (paid["status"], paid["total_satang"]) == ("paid", 100_000)


def test_partial_then_full_refund_returns_exactly_what_was_paid(
    market: Market,
    stripe: StripeState,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    order = market.place_order({"alpha": 1, "beta": 1})
    _pay(market, stripe, order)

    with django_capture_on_commit_callbacks(execute=True):
        market.cancel_store(order, "beta")
        refund = market.buyer.post(f"/api/v1/payments/orders/{order['id']}/refund/")
    assert refund.status_code == 200, refund.content

    assert [r["amount"] for r in stripe.refunds] == ["40000", "100000"]
    assert set(GatewayRefundModel.objects.values_list("status", flat=True)) == {"sent"}


def test_refund_is_retried_while_stripe_is_down_and_sent_once(
    market: Market,
    stripe: StripeState,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    order = market.place_order({"alpha": 1})
    _pay(market, stripe, order)
    stripe.fail_with = [503]
    with django_capture_on_commit_callbacks(execute=True):
        market.buyer.post(f"/api/v1/payments/orders/{order['id']}/refund/")
    saved = GatewayRefundModel.objects.get()
    assert (saved.status, saved.attempts, stripe.refunds) == ("pending", 1, [])

    _backdate(saved.id, timedelta(minutes=5))
    for _ in range(2):
        with django_capture_on_commit_callbacks(execute=True):
            retry_unsent_refunds_task()
    saved.refresh_from_db()
    assert (saved.status, saved.provider_refund_id, len(stripe.refunds)) == ("sent", "re_1", 1)


@pytest.mark.parametrize(
    ("answer", "age", "error"),
    [
        (400, timedelta(minutes=5), "HTTP 400: api_error"),
        (None, timedelta(hours=24), "Not sent within 23 hours"),
    ],
)
def test_refund_that_cannot_be_sent_safely_is_left_for_staff(
    market: Market,
    stripe: StripeState,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
    answer: int | None,
    age: timedelta,
    error: str,
) -> None:
    order = market.place_order({"alpha": 1})
    _pay(market, stripe, order)
    market.buyer.post(f"/api/v1/payments/orders/{order['id']}/refund/")
    stripe.fail_with = [answer] if answer else []
    saved = GatewayRefundModel.objects.get()
    _backdate(saved.id, age)

    with django_capture_on_commit_callbacks(execute=True):
        assert retry_unsent_refunds_task() == 1
    saved.refresh_from_db()
    assert (saved.status, saved.last_error, stripe.refunds) == ("failed", error, [])
    assert retry_unsent_refunds_task() == 0


def _backdate(refund_id: UUID, age: timedelta) -> None:
    GatewayRefundModel.objects.filter(id=refund_id).update(created_at=timezone.now() - age)


def test_stripe_outage_gives_a_clear_error(
    market: Market, stripe: StripeState
) -> None:
    order = market.place_order({"alpha": 1})
    stripe.fail_with = [500]
    res = market.buyer.post(SESSIONS, {"order_id": order["id"]}, format="json")
    assert (res.status_code, res.json()["error"]["code"]) == (502, "payment_gateway_error")


def test_only_the_configured_provider_can_be_used(market: Market, stripe: StripeState) -> None:
    order = market.place_order({"alpha": 1})
    simulated = {"order_id": order["id"], "idempotency_key": "pay-123456"}
    res = market.buyer.post("/api/v1/payments/checkout/", simulated, format="json")
    assert res.status_code == 403
    assert market.buyer.get("/api/v1/payments/config/").json() == {"provider": "stripe"}


def test_demo_data_can_be_seeded_without_calling_stripe(db: None, stripe: StripeState) -> None:
    out = StringIO()
    call_command("seed_demo_marketplace", products=36, orders=12, reset=True, stdout=out)

    assert "12 multi-vendor orders" in out.getvalue()
    assert not GatewayRefundModel.objects.exists()


def test_stripe_is_off_by_default(market: Market) -> None:
    order = market.place_order({"alpha": 1})
    res = market.buyer.post(SESSIONS, {"order_id": order["id"]}, format="json")
    assert res.status_code == 403
    assert _webhook(b"{}", "") == 403
