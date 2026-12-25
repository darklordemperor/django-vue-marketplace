"""Rate limits, password rules, and fail-closed production settings."""

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.test import Client
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

BACKEND_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def limits(monkeypatch: pytest.MonkeyPatch) -> Any:
    cache.clear()

    def _set(**rates: str) -> None:
        for scope, rate in rates.items():
            monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, scope, rate)

    yield _set
    cache.clear()


def _login(email: str, ip: str = "10.0.0.1", **headers: str) -> int:
    res = APIClient(REMOTE_ADDR=ip).post(
        "/api/v1/auth/login/",
        {"email": email, "password": "wrong-password"},
        format="json",
        **headers,
    )
    return int(res.status_code)


@pytest.mark.django_db
def test_login_is_limited_per_ip_and_a_faked_forwarded_header_does_not_help(limits: Any) -> None:
    limits(auth_login="3/min")

    codes = [
        _login(f"user{n}@w6.local", HTTP_X_FORWARDED_FOR=f"203.0.113.{n}") for n in range(4)
    ]

    assert codes == [401, 401, 401, 429]
    assert _login("other@w6.local", ip="10.0.0.2") == 401


@pytest.mark.django_db
def test_one_account_is_limited_even_when_attempts_come_from_many_ips(limits: Any) -> None:
    limits(auth_email="3/min")

    codes = [_login("Victim@w6.local", ip=f"10.0.1.{n}") for n in range(4)]

    assert codes == [401, 401, 401, 429]
    assert _login("someone-else@w6.local", ip="10.0.1.9") == 401


@pytest.mark.django_db
def test_throttled_response_uses_the_error_envelope_and_says_when_to_retry(limits: Any) -> None:
    limits(auth_register="1/min")
    client = APIClient()
    client.post("/api/v1/auth/register/", {}, format="json")

    res = client.post("/api/v1/auth/register/", {}, format="json")

    assert res.status_code == 429
    assert res.json()["error"]["code"] == "http_429"
    assert int(res["Retry-After"]) > 0


@pytest.mark.django_db
def test_admin_login_form_shares_the_limit(limits: Any) -> None:
    limits(auth_login="2/min")
    client = Client()
    form = {"username": "admin@w6.local", "password": "nope"}

    codes = [client.post("/admin/login/", form).status_code for _ in range(3)]

    assert codes == [200, 200, 429]
    assert client.get("/admin/login/").status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("password", ["password", "12345678901", "somchai.jaidee", "Ab1!"])
def test_weak_passwords_are_rejected_on_the_password_field(password: str) -> None:
    res = APIClient().post(
        "/api/v1/auth/register/",
        {"email": "somchai.jaidee@w6.local", "full_name": "Somchai", "password": password},
        format="json",
    )
    assert res.status_code == 400
    assert res.json()["error"]["details"]["password"]


GOOD_ENV = {
    "DJANGO_SECRET_KEY": "k" * 60,
    "DJANGO_ALLOWED_HOSTS": "shop.example.com",
    "POSTGRES_PASSWORD": "a-real-password",
    "FRONTEND_BASE_URL": "https://shop.example.com",
    "EMAIL_HOST": "smtp.example.com",
    "PAYMENT_PROVIDER": "mock_gateway",
    "ALLOW_SIMULATED_PAYMENTS": "true",
    "DEFAULT_FROM_EMAIL": "shop@example.com",
}


@pytest.mark.parametrize(
    ("override", "expected_error"),
    [
        ({}, ""),
        ({"DJANGO_SECRET_KEY": ""}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_SECRET_KEY": "short"}, "DJANGO_SECRET_KEY"),
        ({"DJANGO_ALLOWED_HOSTS": ""}, "DJANGO_ALLOWED_HOSTS"),
        ({"POSTGRES_PASSWORD": "change_me_local_dev_only"}, "POSTGRES_PASSWORD"),
        ({"ALLOW_SIMULATED_PAYMENTS": ""}, "Simulated payments"),
        ({"PAYMENT_PROVIDER": "stripe", "STRIPE_SECRET_KEY": "sk_live_x"}, "test key"),
        ({"PAYMENT_PROVIDER": "stripe", "STRIPE_SECRET_KEY": "sk_test_x"}, "WEBHOOK_SECRET"),
    ],
)
def test_production_settings_refuse_missing_or_example_values(
    override: dict[str, str], expected_error: str
) -> None:
    env = {**os.environ, **GOOD_ENV, **override}
    result = subprocess.run(
        [sys.executable, "-c", "import config.settings.production as s; print(s.DEBUG)"],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if expected_error:
        assert result.returncode != 0
        assert expected_error in result.stderr
    else:
        assert result.stdout.strip() == "False", result.stderr
