"""Every admin action leaves one line that nobody can change afterwards."""

from typing import Any

import pytest
from django.db import DatabaseError, transaction
from django.urls import get_resolver

from apps.accounts.presentation.permissions import IsPlatformAdmin
from apps.audit.infrastructure.persistence import repositories
from apps.audit.infrastructure.persistence.models import AuditEntryModel
from apps.vendors.infrastructure.persistence.models import VendorStoreModel
from tests.wave6.conftest import Market
from tests.wave6.test_concurrency import _earn_95_000_satang, _withdraw

pytestmark = pytest.mark.django_db

HISTORY = "/api/v1/audit/admin/entries/"


def _suspend(market: Market) -> Any:
    store = VendorStoreModel.objects.get(slug="alpha-store")
    return market.admin.post(
        f"/api/v1/vendors/admin/stores/{store.id}/review/",
        {"action": "suspend", "reason": "Fake products"},
        format="json",
        HTTP_X_REQUEST_ID="req-12345678",
    )


def test_the_history_says_who_did_what(market: Market) -> None:
    before = AuditEntryModel.objects.count()
    _earn_95_000_satang(market)
    payout = _withdraw(market.sellers["alpha"], 50_000).json()
    market.admin.post(
        f"/api/v1/payouts/admin/requests/{payout['id']}/review/",
        {"action": "approve", "admin_notes": "Paid by bank"},
        format="json",
    )
    assert _suspend(market).status_code == 200

    history = market.admin.get(HISTORY).json()
    assert history["total_count"] == before + 2
    suspended, paid = history["items"][:2]
    assert (suspended["action"], suspended["target_label"], suspended["note"]) == (
        "store_suspended",
        "Alpha Store",
        "Fake products",
    )
    assert suspended["actor_email"] == "admin@w6.local"
    assert suspended["request_id"] == "req-12345678"
    assert (paid["action"], paid["amount_satang"], paid["note"]) == (
        "payout_approved",
        50_000,
        "Paid by bank",
    )


def test_a_refused_action_leaves_no_line(market: Market) -> None:
    before = AuditEntryModel.objects.count()
    again = market.admin.post(
        "/api/v1/catalog/admin/categories/", {"name": "Desk Gear"}, format="json"
    )
    assert again.status_code == 409
    assert AuditEntryModel.objects.count() == before


def test_an_action_that_cannot_be_written_down_does_not_happen(
    market: Market, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: Any) -> None:
        raise RuntimeError("history is broken")

    monkeypatch.setattr(repositories.DjangoAuditRepository, "add", broken)
    market.admin.raise_request_exception = False
    assert _suspend(market).status_code == 500
    assert VendorStoreModel.objects.get(slug="alpha-store").status == "approved"


def test_the_database_refuses_to_change_or_delete_a_line(market: Market) -> None:
    before = AuditEntryModel.objects.count()
    assert before > 0
    with pytest.raises(DatabaseError, match="only be added to"), transaction.atomic():
        AuditEntryModel.objects.update(actor_email="someone@else.com")
    with pytest.raises(DatabaseError, match="only be added to"), transaction.atomic():
        AuditEntryModel.objects.all().delete()
    assert AuditEntryModel.objects.filter(actor_email="admin@w6.local").count() == before


def test_only_admins_can_read_the_history(market: Market) -> None:
    assert market.buyer.get(HISTORY).status_code == 403
    assert market.sellers["alpha"].get(HISTORY).status_code == 403


def test_no_admin_action_is_forgotten() -> None:
    """A new admin view that changes something must use run_audited."""
    forgotten = []
    stack: list[Any] = list(get_resolver().url_patterns)
    while stack:
        entry = stack.pop()
        stack += getattr(entry, "url_patterns", [])
        view = getattr(getattr(entry, "callback", None), "view_class", None)
        if view is None or IsPlatformAdmin not in getattr(view, "permission_classes", []):
            continue
        for method in ("post", "put", "patch", "delete"):
            handler = getattr(view, method, None)
            if handler and "run_audited" not in handler.__code__.co_names:
                forgotten.append(f"{view.__name__}.{method}")
    assert not forgotten
