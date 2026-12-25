"""Rate limits that DRF's ScopedRateThrottle cannot express on its own."""

import hashlib
from types import SimpleNamespace
from typing import Any

from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from rest_framework.request import Request
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.views import APIView


class EmailRateThrottle(SimpleRateThrottle):
    """Limits attempts against one email address, whichever IP addresses they come from."""

    scope = "auth_email"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        raw = request.data.get("email") if isinstance(request.data, dict) else None
        if not isinstance(raw, str) or not raw.strip():
            return None
        digest = hashlib.sha256(raw.strip().lower().encode()).hexdigest()
        scope = f"{self.scope}_{getattr(view, 'throttle_scope', '')}"
        return str(self.cache_format % {"scope": scope, "ident": digest})


def throttled_admin_login(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    """Django admin's login form, under the same limit as the API login."""
    if request.method == "POST":
        throttle = ScopedRateThrottle()
        view = SimpleNamespace(throttle_scope="auth_login")
        if not throttle.allow_request(request, view):  # type: ignore[arg-type]
            wait = int(throttle.wait() or 60)
            return HttpResponse(
                f"Too many sign-in attempts. Try again in {wait} seconds.",
                status=429,
                headers={"Retry-After": str(wait)},
            )
    return admin.site.login(request, **kwargs)
