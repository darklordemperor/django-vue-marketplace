"""Gives each request an id, one log line and its metrics."""

import logging
import re
import time
from collections.abc import Callable
from uuid import uuid4

from django.http import HttpRequest, HttpResponse
from prometheus_client import Counter, Histogram

from shared_kernel.infrastructure.observability import request_id_var

REQUEST_ID_HEADER = "X-Request-ID"
# Anything else from outside is replaced, so nobody can write their own text into the logs
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{8,64}")
_QUIET_PATHS = frozenset({"/health/", "/metrics"})
_KNOWN_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"})

request_logger = logging.getLogger("marketplace.request")

REQUESTS = Counter(
    "marketplace_http_requests_total", "HTTP requests handled", ["method", "route", "status"]
)
REQUEST_SECONDS = Histogram(
    "marketplace_http_request_duration_seconds", "Time to answer a request", ["method", "route"]
)


class ObservabilityMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self._get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        received = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = received if _SAFE_REQUEST_ID.fullmatch(received) else uuid4().hex
        token = request_id_var.set(request_id)
        started_at = time.perf_counter()
        try:
            response = self._get_response(request)
            response.headers[REQUEST_ID_HEADER] = request_id
            if request.path not in _QUIET_PATHS:
                self._record(request, response, time.perf_counter() - started_at)
            return response
        finally:
            request_id_var.reset(token)

    @staticmethod
    def _record(request: HttpRequest, response: HttpResponse, seconds: float) -> None:
        # The route pattern and known methods only: raw values would add a series for each one
        route = request.resolver_match.route if request.resolver_match else "unmatched"
        method = request.method if request.method in _KNOWN_METHODS else "other"
        REQUESTS.labels(method, route, response.status_code).inc()
        REQUEST_SECONDS.labels(method, route).observe(seconds)
        user = getattr(request, "user", None)
        request_logger.info(
            "request",
            extra={
                "method": request.method,
                # Without the query string, which can hold personal data
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(seconds * 1000, 1),
                "user_id": str(user.pk) if user is not None and user.pk else None,
            },
        )
