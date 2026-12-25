# Unpaid order expiry

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why is stock still held after fifteen minutes?

The deadline makes a pending order eligible for cleanup. Beat schedules work and a Celery worker executes it. The two processes have separate responsibilities.

```mermaid
flowchart TD
    A["Deadline passes"] --> B["Scheduled sweep"] --> C["Lock and recheck"] --> D["Release if still overdue"]
```

[backend/config/settings/base.py · L234–238](../../backend/config/settings/base.py#L234-L238)

```python
CELERY_BEAT_SCHEDULE = {
    "expire-overdue-unpaid-orders-every-60s": {
        "task": "orders.expire_overdue_orders",
        **_SWEEP_EVERY_MINUTE,
    },
```

The schedule requests a sweep every 60 seconds. The same schedule also runs other periodic sweeps and nightly cleanup tasks, listed in [Redis and Celery](../infrastructure/redis-and-celery.md#celery). The task defaults to 100 candidates. A backlog can span several sweeps.

[backend/apps/orders/application/use_cases/expire_and_analytics.py · L55–64](../../backend/apps/orders/application/use_cases/expire_and_analytics.py#L55-L64)

```python
with self._uow_factory():
    locked_order = self._order_repo.get_for_update(order_id)
    if locked_order is None:
        continue
    # Re-verify under row lock in case payment settled concurrently
    if (
        locked_order.status != OrderStatus.PENDING_PAYMENT
        or locked_order.reservation_expires_at > now
    ):
        continue
```

Each candidate has its own unit of work. The worker checks status and time again under lock so a payment that already won is skipped.

## Failure and recovery

The payment status check does not itself enforce the timestamp. An overdue order can remain payable until swept. Inspect overdue counts and worker availability before a manual intervention.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Marketplace analytics](../concept/analytics.md)

---

Previous · [Order and shipment states](../concept/state-machines.md) · Next · [Cancellation and refunds](../concept/refunds.md)
