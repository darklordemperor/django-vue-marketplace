"""Notifications and CSV imports survive a lost queue message or a crashed worker."""

from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from django.utils import timezone
from kombu.exceptions import OperationalError

from apps.catalog.container import CatalogContainer
from apps.catalog.infrastructure.persistence.models import ProductImportJobModel, ProductModel
from apps.catalog.tasks import process_csv_import_job_task, requeue_stalled_csv_imports_task
from apps.notifications.container import NotificationsContainer
from apps.notifications.domain.entities import OutboxStatus
from apps.notifications.infrastructure.persistence.models import (
    NotificationModel,
    OutboxEventModel,
)
from apps.notifications.infrastructure.tasks import (
    process_outbox_event_task,
    redeliver_outbox_events_task,
)
from tests.wave6.conftest import Market

IMPORTS = "/api/v1/catalog/seller/imports/"


def _queue_down(*args: object, **kwargs: object) -> None:
    raise OperationalError("Redis is down")


def _enqueue_notification() -> UUID:
    return NotificationsContainer.enqueue_outbox_notification_use_case().execute(
        topic="test",
        recipient_user_id=uuid4(),
        category="order",
        title="Hello",
        body="World",
    )


def _age(model: Any, record_id: UUID, minutes: int) -> None:
    then = timezone.now() - timedelta(minutes=minutes)
    model.objects.filter(id=record_id).update(created_at=then, updated_at=then)


@pytest.mark.django_db(transaction=True)
def test_notification_lost_while_the_queue_was_down_is_delivered_once_by_the_sweeper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(process_outbox_event_task, "delay", _queue_down)
    event_id = _enqueue_notification()
    assert NotificationModel.objects.count() == 0

    assert redeliver_outbox_events_task() == 0, "too fresh: a worker may still be on it"
    _age(OutboxEventModel, event_id, minutes=2)
    assert redeliver_outbox_events_task() == 1
    assert redeliver_outbox_events_task() == 0
    assert NotificationModel.objects.count() == 1


@pytest.mark.django_db
def test_an_event_that_keeps_failing_does_not_block_others_and_is_given_up() -> None:
    broken, healthy = _enqueue_notification(), _enqueue_notification()
    OutboxEventModel.objects.filter(id=broken).update(payload={"recipient_user_id": "not-a-uuid"})
    _age(OutboxEventModel, broken, minutes=3)
    _age(OutboxEventModel, healthy, minutes=2)

    assert [redeliver_outbox_events_task() for _ in range(7)] == [1, 0, 0, 0, 0, 0, 0]

    event = OutboxEventModel.objects.get(id=broken)
    assert (event.status, event.attempts) == (OutboxStatus.FAILED.value, 5)


def _csv(rows: int, prefix: str = "BG") -> str:
    lines = [f"Item {prefix} {n},{{slug}},{prefix}-{n},10.00,5,,\n" for n in range(rows)]
    return "name,category_slug,sku_code,price_thb,initial_stock,description,attributes\n" + "".join(
        lines
    )


def _category_slug() -> str:
    return CatalogContainer.list_active_categories_query().execute()[0].slug


def _upload(market: Market, csv_text: str) -> dict[str, Any]:
    client = market.sellers["alpha"]
    body = {"filename": "bg.csv", "csv_text": csv_text.replace("{slug}", _category_slug())}
    res = client.post(IMPORTS, body, format="json")
    assert res.status_code == 201, res.content
    job: dict[str, Any] = res.json()
    return job


def test_import_accepted_while_the_queue_is_down_runs_later(
    market: Market, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(process_csv_import_job_task, "delay", _queue_down)
        job = _upload(market, _csv(3))
    assert (job["status"], job["imported_count"]) == ("pending", 0)
    assert requeue_stalled_csv_imports_task() == 0

    _age(ProductImportJobModel, UUID(job["id"]), minutes=5)
    assert requeue_stalled_csv_imports_task() == 1

    done = market.sellers["alpha"].get(IMPORTS).json()[0]
    assert (done["status"], done["imported_count"]) == ("completed", 3)
    assert ProductImportJobModel.objects.get(id=job["id"]).source_csv == ""
    assert requeue_stalled_csv_imports_task() == 0


def test_import_continues_after_a_crash_without_repeating_rows(
    market: Market, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(process_csv_import_job_task, "delay", _queue_down)
        job = _upload(market, _csv(4))
    products_before = ProductModel.objects.count()

    use_case = CatalogContainer.process_seller_csv_import_use_case()
    real_record = use_case._import_repo.record_row
    calls = 0

    def crash_on_third_row(**kwargs: Any) -> None:
        nonlocal calls
        calls += 1
        if calls == 3:
            raise KeyboardInterrupt
        real_record(**kwargs)

    monkeypatch.setattr(use_case._import_repo, "record_row", crash_on_third_row)
    with pytest.raises(KeyboardInterrupt):
        use_case.execute(UUID(job["id"]))
    assert ProductModel.objects.count() == products_before + 2, "the third row was rolled back"

    process_csv_import_job_task(job["id"])
    process_csv_import_job_task(job["id"])

    saved = ProductImportJobModel.objects.get(id=job["id"])
    assert (saved.status, saved.imported_count, saved.failed_count) == ("completed", 4, 0)
    assert ProductModel.objects.count() == products_before + 4


def test_rows_with_impossible_values_are_reported_and_the_rest_imported(market: Market) -> None:
    good = _csv(1)
    bad = (
        "Too dear,{slug},BG-INF,inf,1,,\n"
        "Too much,{slug},BG-BIG,10,99999999999999999999,,\n"
        f"{'x' * 400},{{slug}},BG-LONG,10,1,,\n"
    )
    job = _upload(market, good + bad)

    assert (job["status"], job["imported_count"], job["failed_count"]) == ("completed", 1, 3)
    assert [e["row_number"] for e in job["row_errors"]] == [3, 4, 5]
