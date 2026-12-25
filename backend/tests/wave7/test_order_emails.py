"""Buyers get an email when an order is paid, shipped, or a dispute is decided."""

from datetime import timedelta
from smtplib import SMTPException, SMTPRecipientsRefused
from typing import Any

import pytest
from django.core import mail
from django.utils import timezone

from apps.notifications.infrastructure import mailer
from apps.notifications.infrastructure.persistence.models import NotificationEmailModel
from apps.notifications.infrastructure.tasks import (
    retry_unsent_emails_task,
    send_notification_email_task,
)
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db(transaction=True)


def _advance(market: Market, order: dict[str, Any], *steps: str) -> None:
    shipment = market.sub_order(order, "alpha")["id"]
    for step in steps:
        res = market.sellers["alpha"].post(
            f"/api/v1/orders/seller/sub-orders/{shipment}/fulfillment/",
            {"target_status": step, "tracking_number": "TH-123"},
            format="json",
        )
        assert res.status_code == 200, res.content


def _paid_order(market: Market) -> dict[str, Any]:
    order = market.place_order({"alpha": 1})
    market.pay(order["id"])
    return order


def _make_retry_due() -> None:
    NotificationEmailModel.objects.update(next_attempt_at=timezone.now() - timedelta(seconds=1))


def test_paid_and_shipped_orders_are_emailed_but_not_every_step(market: Market) -> None:
    mail.outbox.clear()
    order = _paid_order(market)
    _advance(market, order, "packed", "shipped", "delivered")

    number = order["order_number"]
    assert [m.subject for m in mail.outbox] == [
        f"Payment confirmed for {number}",
        f"Alpha Store: {number} is shipped",
    ]
    shipped = mail.outbox[1]
    assert shipped.to == ["buyer@w6.local"]
    assert "Tracking: TH-123" in shipped.body
    assert f"/orders/{order['id']}" in shipped.body


def test_an_email_is_sent_once_even_if_its_task_runs_twice(market: Market) -> None:
    mail.outbox.clear()
    _paid_order(market)
    email = NotificationEmailModel.objects.get()

    send_notification_email_task(str(email.id))
    _make_retry_due()
    assert retry_unsent_emails_task() == 0
    assert len(mail.outbox) == 1


def test_a_mail_server_outage_delays_the_email_but_not_the_payment(
    market: Market, monkeypatch: pytest.MonkeyPatch
) -> None:
    def down(*args: Any, **kwargs: Any) -> int:
        raise SMTPException("421 try later")

    mail.outbox.clear()
    with monkeypatch.context() as patch:
        patch.setattr(mailer, "send_mail", down)
        order = _paid_order(market)
        assert market.get_order(order["id"])["status"] == "paid"
        assert retry_unsent_emails_task() == 0, "not due yet"
    assert mail.outbox == []

    _make_retry_due()
    assert retry_unsent_emails_task() == 1
    assert len(mail.outbox) == 1
    email = NotificationEmailModel.objects.get()
    assert (email.status, email.attempts) == ("sent", 2)


def test_an_address_that_does_not_exist_is_given_up_at_once(
    market: Market, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(*args: Any, **kwargs: Any) -> int:
        raise SMTPRecipientsRefused({"buyer@w6.local": (550, b"no such user")})

    monkeypatch.setattr(mailer, "send_mail", refused)
    _paid_order(market)
    email = NotificationEmailModel.objects.get()
    assert (email.status, email.last_error) == ("failed", "SMTPRecipientsRefused")


def test_a_store_name_cannot_break_the_email_subject(market: Market) -> None:
    from apps.vendors.infrastructure.persistence.models import VendorStoreModel

    VendorStoreModel.objects.filter(slug="alpha-store").update(store_name="Alpha\nBcc: x@y.z")
    mail.outbox.clear()
    order = market.place_order({"alpha": 1})
    market.pay(order["id"])
    shipment = order["sub_orders"][0]["id"]
    for step in ("packed", "shipped"):
        market.sellers["alpha"].post(
            f"/api/v1/orders/seller/sub-orders/{shipment}/fulfillment/",
            {"target_status": step, "tracking_number": "TH-1"},
            format="json",
        )
    assert "\n" not in mail.outbox[-1].subject
    assert mail.outbox[-1].to == ["buyer@w6.local"]
