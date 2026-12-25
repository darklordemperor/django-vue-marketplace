"""Nightly jobs delete what is no longer needed, and nothing else."""

from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.accounts.infrastructure.tasks import delete_expired_sign_ins_task
from apps.notifications.domain.entities import OutboxStatus
from apps.notifications.infrastructure.persistence.models import OutboxEventModel
from apps.notifications.infrastructure.tasks import delete_old_outbox_events_task
from config.celery import app
from shared_kernel.infrastructure.cleanup import delete_in_batches
from tests.wave6.conftest import Market

pytestmark = pytest.mark.django_db


def test_only_expired_sign_ins_are_deleted(market: Market) -> None:
    now = timezone.now()
    for age_days in (1, 8):
        token = OutstandingToken.objects.create(
            jti=uuid4().hex, token="x", expires_at=now - timedelta(days=age_days)
        )
        BlacklistedToken.objects.create(token=token)
    valid = OutstandingToken.objects.create(
        jti=uuid4().hex, token="x", expires_at=now + timedelta(days=6)
    )
    BlacklistedToken.objects.create(token=valid)

    assert delete_expired_sign_ins_task() == 2

    # A signed-out token that could still work must stay on the list
    assert [entry.token_id for entry in BlacklistedToken.objects.all()] == [valid.id]
    assert market.buyer.get("/api/v1/auth/me/").status_code == 200


def test_only_old_delivered_events_are_deleted() -> None:
    now = timezone.now()
    for status, age_days in (
        (OutboxStatus.PROCESSED, 31),
        (OutboxStatus.PROCESSED, 29),
        (OutboxStatus.FAILED, 90),
        (OutboxStatus.PENDING, 90),
    ):
        OutboxEventModel.objects.create(
            topic=f"{status.value}-{age_days}",
            status=status.value,
            processed_at=now - timedelta(days=age_days),
        )

    assert delete_old_outbox_events_task() == 1
    assert set(OutboxEventModel.objects.values_list("topic", flat=True)) == {
        "processed-29",
        "failed-90",
        "pending-90",
    }


def test_rows_are_deleted_a_few_at_a_time() -> None:
    OutboxEventModel.objects.bulk_create(OutboxEventModel(topic="t") for _ in range(7))
    assert delete_in_batches(OutboxEventModel.objects.all(), batch_size=3) == 7


def test_every_scheduled_task_exists() -> None:
    app.loader.import_default_modules()
    scheduled = {entry["task"] for entry in app.conf.beat_schedule.values()}
    assert scheduled <= set(app.tasks)
