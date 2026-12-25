"""Prometheus metrics page. The production proxy doesn't publish it, so only the internal
network can read it."""

import logging
import os
from collections.abc import Iterable

from django.conf import settings
from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.views.decorators.http import require_safe
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, CollectorRegistry, generate_latest
from prometheus_client.core import GaugeMetricFamily, Metric
from prometheus_client.multiprocess import MultiProcessCollector
from prometheus_client.registry import Collector
from redis import Redis
from redis.exceptions import RedisError

from apps.notifications.infrastructure.persistence.models import (
    NotificationEmailModel,
    OutboxEventModel,
)
from apps.payments.infrastructure.persistence.models import GatewayRefundModel

logger = logging.getLogger(__name__)


class BackgroundWorkCollector(Collector):
    """Work that is waiting. A number that keeps growing means the worker or beat is down."""

    def collect(self) -> Iterable[Metric]:
        try:
            with Redis.from_url(
                settings.CELERY_BROKER_URL, socket_connect_timeout=2, socket_timeout=2
            ) as redis:
                waiting = int(str(redis.llen("celery")))
            yield GaugeMetricFamily(
                "marketplace_task_queue_length", "Tasks waiting for a worker", value=waiting
            )
        except RedisError:
            logger.warning("Could not read the task queue length", exc_info=True)

        for name, text, model in (
            ("marketplace_outbox_events", "Notification events by status", OutboxEventModel),
            ("marketplace_notification_emails", "Emails by status", NotificationEmailModel),
            ("marketplace_gateway_refunds", "Provider refunds by status", GatewayRefundModel),
        ):
            field = model._meta.get_field("status")
            counts = {str(value): 0 for value, _ in field.choices or ()}
            counts.update(
                model._default_manager.order_by()
                .values_list("status")
                .annotate(total=Count("id"))
            )
            gauge = GaugeMetricFamily(name, text, labels=["status"])
            for status, total in counts.items():
                gauge.add_metric([status], total)
            yield gauge


@require_safe
def metrics_view(request: HttpRequest) -> HttpResponse:
    work = CollectorRegistry()
    work.register(BackgroundWorkCollector())
    if os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        # Adds up the numbers of every gunicorn process
        requests = CollectorRegistry()
        MultiProcessCollector(requests)
    else:
        requests = REGISTRY
    return HttpResponse(
        generate_latest(requests) + generate_latest(work), content_type=CONTENT_TYPE_LATEST
    )
