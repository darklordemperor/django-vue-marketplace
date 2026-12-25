"""An approval pays out only money the seller still has."""

import pytest

from apps.orders.infrastructure.persistence.models import SellerSubOrderModel
from apps.payouts.infrastructure.persistence.models import EarningsHoldModel
from tests.wave6.conftest import Market
from tests.wave6.test_concurrency import _earn_95_000_satang, _withdraw

pytestmark = pytest.mark.django_db


def test_a_payout_is_not_approved_after_a_refund_took_the_money_back(market: Market) -> None:
    _earn_95_000_satang(market)
    # As for a sale from before earnings were held: it can be paid out and disputed later
    EarningsHoldModel.objects.all().delete()
    SellerSubOrderModel.objects.update(delivered_at=None, receipt_confirmed_at=None)
    request = _withdraw(market.sellers["alpha"], 95_000).json()
    order = market.buyer.get("/api/v1/orders/").json()["items"][0]
    shipment = market.sub_order(order, "alpha")["id"]
    dispute = market.buyer.post(
        f"/api/v1/orders/{order['id']}/sub-orders/{shipment}/dispute/",
        {"reason": "It arrived broken"},
        format="json",
    ).json()
    resolved = market.admin.post(
        f"/api/v1/orders/admin/disputes/{dispute['id']}/resolve/",
        {"decision": "approve_refund"},
        format="json",
    )
    assert resolved.status_code == 200, resolved.content

    review = f"/api/v1/payouts/admin/requests/{request['id']}/review/"
    approved = market.admin.post(review, {"action": "approve"}, format="json")
    assert approved.status_code == 409, approved.content
    assert "0 satang" in approved.json()["error"]["message"]

    rejected = market.admin.post(review, {"action": "reject"}, format="json")
    assert rejected.status_code == 200, rejected.content
    wallet = market.sellers["alpha"].get("/api/v1/payouts/seller/wallet/").json()
    assert (wallet["paid_out_satang"], wallet["available_balance_satang"]) == (0, 0)


def test_two_requests_within_the_balance_can_both_be_approved(market: Market) -> None:
    _earn_95_000_satang(market)
    for amount_satang in (60_000, 35_000):
        request = _withdraw(market.sellers["alpha"], amount_satang).json()
        res = market.admin.post(
            f"/api/v1/payouts/admin/requests/{request['id']}/review/",
            {"action": "approve"},
            format="json",
        )
        assert res.status_code == 200, res.content
