# Nightly data retention and batched cleanup

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## How does the marketplace remove old tokens and events without locking the database?

Expired refresh tokens, Django admin sessions, and delivered outbox events accumulate over time. Deleting millions of rows in one giant SQL `DELETE` can hold locks and stall checkout. Instead, nightly Celery Beat tasks delete expired rows in short batches of 1,000.

```mermaid
flowchart TD
    A["Nightly Beat trigger (20:10 / 20:20 UTC)"] --> B["Select up to 1,000 primary keys"]
    B --> C{"Any rows left?"}
    C -->|Yes| D["Delete batch in short transaction"] --> B
    C -->|No| E["Return total deleted"]
```

[backend/shared_kernel/infrastructure/cleanup.py · L6–14](../../backend/shared_kernel/infrastructure/cleanup.py#L6-L14)

```python
def delete_in_batches(rows: models.QuerySet[models.Model], *, batch_size: int = 1_000) -> int:
    """Delete `rows` in short transactions, so nobody waits long for a lock."""
    total = 0
    while True:
        ids = list(rows.order_by("pk").values_list("pk", flat=True)[:batch_size])
        if not ids:
            return total
        rows.model._default_manager.filter(pk__in=ids).delete()
        total += len(ids)
```

Each iteration fetches up to 1,000 primary keys ordered by `pk` and deletes only those IDs, committing each batch immediately under Django's autocommit mode so concurrent requests wait at most for one small slice.

[backend/apps/accounts/infrastructure/tasks.py · L32–42](../../backend/apps/accounts/infrastructure/tasks.py#L32-L42)

```python
@shared_task(name="accounts.delete_expired_sign_ins")
def delete_expired_sign_ins_task() -> int:
    """Nightly: forget sign-in tokens and admin sessions that stopped working by themselves."""
    from django.contrib.sessions.models import Session
    from django.utils import timezone
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    now = timezone.now()
    return delete_in_batches(
        OutstandingToken.objects.filter(expires_at__lt=now)
    ) + delete_in_batches(Session.objects.filter(expire_date__lt=now))
```

Two nightly schedules run during quiet hours in Thailand (20:10 UTC = 03:10 ICT and 20:20 UTC = 03:20 ICT, configured in [base.py](../../backend/config/settings/base.py#L254-L263)):

| Task | Schedule (UTC) | Scope | Preserved |
| :--- | :--- | :--- | :--- |
| `accounts.delete_expired_sign_ins` | `20:10` daily | Expired `OutstandingToken` and `Session` rows | Active tokens and unexpired sessions |
| `notifications.delete_old_outbox_events` | `20:20` daily | `OutboxEventModel` with `status="processed"` older than 30 days | Pending and `failed` events stay for investigation |

## Failure and recovery

Each nightly task has `expires: 3600` seconds so missed schedules during maintenance do not pile up. If a worker stops mid-run, already committed batches stay deleted and the next run finishes the remainder. Failed outbox events are never pruned automatically; operators must inspect or clean them manually.

## How to check

From `backend/` with [isolated test services](local-environment.md), run `uv run pytest tests/wave7/test_cleanup.py`. Expect the suite to pass, verifying batch deletion, preservation of active sessions/tokens, and retention of failed or recent outbox events.

Related · [Redis and Celery](redis-and-celery.md) · [Notification delivery](../concept/inbox.md)

---

Previous · [Redis and Celery](redis-and-celery.md) · Next · [Category and facet caching](cache.md)
