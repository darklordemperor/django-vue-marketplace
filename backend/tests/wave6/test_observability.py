"""Request ids, JSON logs and the metrics page."""

import json
import logging
import sys

import pytest
from django.test import Client

from apps.payments.infrastructure.persistence.models import GatewayRefundModel
from shared_kernel.infrastructure.observability import JsonFormatter, request_id_var

pytestmark = pytest.mark.django_db


def test_each_response_has_an_id_and_a_safe_one_is_kept() -> None:
    client = Client()
    first = client.get("/health/")["X-Request-ID"]
    assert first and first != client.get("/health/")["X-Request-ID"]
    kept = client.get("/health/", headers={"X-Request-ID": "proxy-12345678"})
    assert kept["X-Request-ID"] == "proxy-12345678"


@pytest.mark.parametrize("bad", ["short", "x" * 65, 'fake", "level": "ERROR', "ไทยไทยไทยไทย"])
def test_an_unsafe_id_from_outside_is_replaced(bad: str) -> None:
    assert Client().get("/health/", headers={"X-Request-ID": bad})["X-Request-ID"] != bad


def test_a_request_writes_one_line_without_its_query_string(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="marketplace.request"):
        response = Client().get("/api/v1/catalog/products/?q=private-words")
    (record,) = [r for r in caplog.records if r.name == "marketplace.request"]
    line = json.loads(JsonFormatter().format(record))
    assert (line["method"], line["status"]) == ("GET", response.status_code)
    assert line["path"] == "/api/v1/catalog/products/"
    assert "private-words" not in json.dumps(line)


def test_the_json_line_has_the_request_id_and_the_error() -> None:
    token = request_id_var.set("req-12345678")
    try:
        raise ValueError("boom\nsecond line")
    except ValueError:
        record = logging.makeLogRecord(
            {"name": "x", "levelname": "ERROR", "msg": "failed", "exc_info": sys.exc_info()}
        )
        text = JsonFormatter().format(record)
    finally:
        request_id_var.reset(token)
    assert "\n" not in text
    line = json.loads(text)
    assert line["request_id"] == "req-12345678"
    assert "ValueError: boom" in line["exception"]


def test_metrics_count_requests_by_route_and_show_waiting_work() -> None:
    client = Client()
    client.get("/api/v1/catalog/products/no-such-product/")
    client.get("/nothing-here-at-all/")
    GatewayRefundModel.objects.create(
        payment_reference="pi_1", amount_satang=100, idempotency_key="metrics-1", status="failed"
    )
    text = client.get("/metrics").content.decode()
    assert 'route="api/v1/catalog/products/<slug:slug>/",status="404"' in text
    assert "no-such-product" not in text
    assert 'route="unmatched",status="404"' in text
    assert "nothing-here-at-all" not in text
    assert 'marketplace_gateway_refunds{status="failed"} 1.0' in text
    assert 'marketplace_outbox_events{status="pending"} 0.0' in text
