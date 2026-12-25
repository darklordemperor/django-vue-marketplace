"""Changing the password while signed in."""

from typing import Any

import pytest
from rest_framework.test import APIClient

from tests.wave6.conftest import PASSWORD, Market, login

pytestmark = pytest.mark.django_db

EMAIL, NEW = "buyer@w6.local", "Another-Password-2026"


def _change(client: APIClient, current: str, new: str) -> Any:
    return client.post(
        "/api/v1/auth/password/change/",
        {"current_password": current, "new_password": new},
        format="json",
    )


def test_this_device_stays_signed_in_and_the_others_are_signed_out(market: Market) -> None:
    other_device = login(EMAIL)

    changed = _change(market.buyer, PASSWORD, NEW)
    assert changed.status_code == 200, changed.content

    assert other_device.get("/api/v1/auth/me/").status_code == 401
    this_device = APIClient()
    this_device.credentials(HTTP_AUTHORIZATION=f"Bearer {changed.json()['access_token']}")
    assert this_device.get("/api/v1/auth/me/").json()["email"] == EMAIL

    codes = [
        APIClient()
        .post("/api/v1/auth/login/", {"email": EMAIL, "password": password}, format="json")
        .status_code
        for password in (PASSWORD, NEW)
    ]
    assert codes == [401, 200]


@pytest.mark.parametrize(
    ("current", "new", "field"),
    [("Wrong-Password-1", NEW, "current_password"), (PASSWORD, "12345678", "password")],
)
def test_a_wrong_or_weak_password_changes_nothing(
    market: Market, current: str, new: str, field: str
) -> None:
    refused = _change(market.buyer, current, new)
    assert refused.status_code == 400, refused.content
    assert field in refused.json()["error"]["details"]
    assert market.buyer.get("/api/v1/auth/me/").status_code == 200


def test_a_visitor_cannot_change_a_password(market: Market) -> None:
    assert _change(APIClient(), PASSWORD, NEW).status_code == 401
