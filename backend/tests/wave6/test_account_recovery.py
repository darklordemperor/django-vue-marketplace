"""Password reset and email confirmation through emailed links."""

import re
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import timedelta
from typing import Any

import pytest
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.infrastructure.persistence.models import UserModel

EMAIL = "mali@w6.local"
OLD, NEW = "First-Password-2026", "Second-Password-2026"
CaptureOnCommit = Callable[..., AbstractContextManager[Any]]


@pytest.fixture
def signed_up(db: None, django_capture_on_commit_callbacks: CaptureOnCommit) -> dict[str, Any]:
    with django_capture_on_commit_callbacks(execute=True):
        res = APIClient().post(
            "/api/v1/auth/register/",
            {"email": EMAIL, "full_name": "Mali Dee", "password": OLD},
            format="json",
        )
    assert res.status_code == 201, res.content
    body: dict[str, Any] = res.json()
    return body


def _post(path: str, body: dict[str, str]) -> Any:
    return APIClient().post(f"/api/v1/auth/{path}", body, format="json")


def _login(password: str) -> int:
    return int(_post("login/", {"email": EMAIL, "password": password}).status_code)


def _token_in_last_email(page: str) -> str:
    found = re.search(rf"/auth/{page}#token=(\S+)", str(mail.outbox[-1].body))
    assert found, mail.outbox[-1].body
    return found.group(1)


def _reset_token() -> str:
    assert _post("password-reset/", {"email": EMAIL}).status_code == 202
    return _token_in_last_email("reset-password")


def _bearer(token: str) -> APIClient:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_reset_link_changes_the_password_once_and_signs_out_every_device(
    signed_up: dict[str, Any],
) -> None:
    token = _reset_token()
    session = _bearer(signed_up["tokens"]["access_token"])
    assert session.get("/api/v1/auth/me/").status_code == 200

    confirm = {"token": token, "new_password": NEW}
    assert _post("password-reset/confirm/", confirm).status_code == 204

    assert (_login(OLD), _login(NEW)) == (401, 200)
    assert session.get("/api/v1/auth/me/").status_code == 401
    refresh = _post("refresh/", {"refresh_token": signed_up["tokens"]["refresh_token"]})
    assert refresh.status_code == 401
    again = _post("password-reset/confirm/", {"token": token, "new_password": OLD})
    assert again.status_code == 400
    assert again.json()["error"]["code"] == "invalid_account_link"


def test_reset_answers_the_same_for_unknown_and_disabled_accounts_but_sends_nothing(
    signed_up: dict[str, Any],
) -> None:
    known = _post("password-reset/", {"email": EMAIL})
    mail.outbox.clear()
    UserModel.objects.filter(email=EMAIL).update(is_active=False)

    disabled = _post("password-reset/", {"email": EMAIL})
    unknown = _post("password-reset/", {"email": "nobody@w6.local"})

    assert {(r.status_code, r.content) for r in (known, disabled, unknown)} == {(202, b"")}
    assert mail.outbox == []


def test_weak_password_is_refused_and_the_link_still_works(signed_up: dict[str, Any]) -> None:
    token = _reset_token()

    weak = _post("password-reset/confirm/", {"token": token, "new_password": "password"})

    assert weak.status_code == 400
    assert weak.json()["error"]["details"]["password"]
    ok = _post("password-reset/confirm/", {"token": token, "new_password": NEW})
    assert ok.status_code == 204


def test_expired_and_garbage_reset_tokens_are_refused(
    signed_up: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _reset_token()
    real_now = PasswordResetTokenGenerator._now  # type: ignore[attr-defined]
    monkeypatch.setattr(
        PasswordResetTokenGenerator, "_now", lambda self: real_now(self) + timedelta(minutes=61)
    )
    for bad in (token, "", "not-a-token", "f" * 32 + "abc-def"):
        res = _post("password-reset/confirm/", {"token": bad, "new_password": NEW})
        assert res.status_code == 400
    assert _login(OLD) == 200


def test_sign_up_sends_a_link_that_confirms_the_address(signed_up: dict[str, Any]) -> None:
    assert signed_up["user"]["is_email_verified"] is False
    assert mail.outbox[-1].to == [EMAIL]
    token = _token_in_last_email("verify-email")

    assert _post("email/verify/", {"token": token + "x"}).status_code == 400
    assert _post("email/verify/", {"token": token}).status_code == 204
    assert _post("email/verify/", {"token": token}).status_code == 204

    session = _bearer(signed_up["tokens"]["access_token"])
    assert session.get("/api/v1/auth/me/").json()["is_email_verified"] is True
    mail.outbox.clear()
    assert session.post("/api/v1/auth/email/resend/").status_code == 202
    assert mail.outbox == []


def test_confirmation_can_be_resent_and_does_not_cover_a_changed_address(
    signed_up: dict[str, Any],
) -> None:
    session = _bearer(signed_up["tokens"]["access_token"])
    assert session.post("/api/v1/auth/email/resend/").status_code == 202
    token = _token_in_last_email("verify-email")
    UserModel.objects.filter(email=EMAIL).update(email="other@w6.local")

    assert _post("email/verify/", {"token": token}).status_code == 400
