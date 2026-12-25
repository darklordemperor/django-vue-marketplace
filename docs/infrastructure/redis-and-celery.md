# Redis and Celery

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## What depends on Redis besides faster browsing?

A store can show stale filters while a worker waits for queued work. Cache values, sale counters and Celery messages use the same configured Redis location.

[backend/config/settings/base.py · L206–217](../../backend/config/settings/base.py#L206-L217)

```python
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6380/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
```

The cache location also supplies broker and result URLs. A broad clear can remove unrelated work, so keep disposable demo data on isolated services.

[backend/config/settings/test.py · L17–24](../../backend/config/settings/test.py#L17-L24)

```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dvm-test-cache",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
```

Tests replace the cache and task execution policy. A separate Redis ping confirms connectivity only. Test success cannot prove worker delivery or distributed counter behavior.

## Failure and recovery

Redis errors may propagate through repository reads and quota claims. No general fallback or circuit breaker appears here. Inspect connectivity and task consumers separately. Avoid clearing shared Redis during diagnosis.

## Service configuration

Image: `redis:8-alpine` (container `dvm-redis8`, volume `dvm_redis8_data`). One Redis database (`REDIS_URL`, default `redis://127.0.0.1:6380/0`) serves three roles: Django cache, Celery broker, and Celery result backend.

## Cache (versioned read-through via `FreshCache`)

Django's built-in `django.core.cache.backends.redis.RedisCache` is used behind [FreshCache](cache.md). Caching lives only in `infrastructure/` repositories, so use cases do not know it exists.

| Prefix | TTL | Owner | Version bumped after commit when |
| :--- | :--- | :--- | :--- |
| `catalog:active_categories:v2:` | 300 s | `DjangoCatalogRepository` | A category is created |
| `catalog:facets:v2:` | 180 s | `DjangoCatalogRepository` | Products change in that category |
| `vendors:public_store:v2:` | 300 s | `DjangoVendorRepository` | The store is reviewed or updated |

Illustrative pseudocode for cache misses follows.

```python
cached = cache.get(key)
if cached is not None:
    return cached
value = load_from_postgres()
cache.set(key, value, timeout=TTL)
return value
```

## Flash-sale quota gate

File: `apps/catalog/infrastructure/adapters/flash_sale_gate.py` (`RedisFlashSaleQuotaGate`, implements `FlashSaleQuotaGatePort`).

A flash sale can get a burst of checkouts. The use case increments a locked PostgreSQL row before consulting a Redis counter.

```mermaid
sequenceDiagram
  participant UC as ClaimFlashSaleQuotaUseCase
  participant DB as flash_sale_items (FOR UPDATE)
  participant R as Redis counter
  UC->>DB: lock item, check limit and save increased sold_count
  UC->>R: cache.add(key, previous count) then cache.incr(key, qty)
  alt new total <= quota_limit
    R-->>UC: allowed
    UC->>UC: continue checkout before SQL commit
  else over quota
    R-->>UC: over limit
    UC->>R: cache.decr(key, qty)
    UC-->>UC: raise ConflictDomainError → HTTP 409
  end
```

- `cache.add` seeds the counter from the database only if it does not exist yet (TTL 86,400 s).
- Redis increments are separate from the SQL transaction. An over-limit gate result reverses its own increment. A later SQL rollback can leave the counter ahead. The next claim that would be refused compares it with the locked row and corrects it.

## Celery

Bootstrap: `config/celery.py`

```python
app = Celery("marketplace")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
```

Serialization is JSON only (`CELERY_ACCEPT_CONTENT = ["json"]`). Tasks are thin wrappers that call a container use case, so the same logic also runs from management commands and tests.

### Registered tasks

| Task name | File | Purpose |
| :--- | :--- | :--- |
| `orders.expire_overdue_orders` | `apps/orders/infrastructure/tasks.py` | Cancels unpaid orders past `reservation_expires_at` and releases stock (batch of 100) |
| `notifications.process_outbox_event` | `apps/notifications/infrastructure/tasks.py` | Turns an outbox event into a notification row (and optional email row) |
| `notifications.redeliver_outbox_events` | `apps/notifications/infrastructure/tasks.py` | Delivers events whose first attempt was lost, at most five times |
| `notifications.send_notification_email`, `notifications.retry_unsent_emails` | `apps/notifications/infrastructure/tasks.py` | Sends saved order emails with exponential backoff and retries due ones |
| `notifications.delete_old_outbox_events` | `apps/notifications/infrastructure/tasks.py` | Nightly batched cleanup of processed outbox events older than 30 days |
| `catalog.process_csv_import_job` | `apps/catalog/tasks.py` | Imports a saved CSV job row by row and can resume |
| `catalog.requeue_stalled_csv_imports` | `apps/catalog/tasks.py` | Queues imports again that stopped moving |
| `accounts.send_verification_email`, `accounts.send_password_reset_email` | `apps/accounts/infrastructure/tasks.py` | Account emails, with retries |
| `accounts.delete_expired_sign_ins` | `apps/accounts/infrastructure/tasks.py` | Nightly batched cleanup of expired JWT tokens and Django sessions |
| `payments.send_gateway_refund`, `payments.retry_unsent_refunds` | `apps/payments/infrastructure/tasks.py` | Sends saved refunds to Stripe and retries them |

### Beat schedule (`CELERY_BEAT_SCHEDULE`)

| Entry | Task | Schedule |
| :--- | :--- | :--- |
| `expire-overdue-unpaid-orders-every-60s` | `orders.expire_overdue_orders` | Every 60 s |
| `redeliver-outbox-events-every-60s` | `notifications.redeliver_outbox_events` | Every 60 s |
| `retry-unsent-refunds-every-60s` | `payments.retry_unsent_refunds` | Every 60 s |
| `requeue-stalled-csv-imports-every-60s` | `catalog.requeue_stalled_csv_imports` | Every 60 s |
| `retry-unsent-emails-every-60s` | `notifications.retry_unsent_emails` | Every 60 s |
| `delete-expired-sign-ins-nightly` | `accounts.delete_expired_sign_ins` | Daily 20:10 UTC (03:10 ICT) |
| `delete-old-outbox-events-nightly` | `notifications.delete_old_outbox_events` | Daily 20:20 UTC (03:20 ICT) |

A task leaves the queue only when it is done, so a crashed worker doesn’t lose it. It may then run twice, and every task is safe to repeat.

### Running

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run celery -A config worker -l info --pool=solo   # --pool=solo is the local Windows example
# Separate terminal in backend/
uv run celery -A config beat -l info
```

Local settings run tasks inside the web process, so only the scheduled sweeps need these two. Set `CELERY_TASK_ALWAYS_EAGER=false` to send tasks to the worker as in [production](production.md). Without Beat, scheduled expiry stalls, but you can run the expiry sweep with `uv run python manage.py expire_overdue_orders` or the admin expiry action.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Nightly data retention and batched cleanup](cleanup.md) · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [Catalog query cost](query-cost.md) · Next · [Nightly data retention and batched cleanup](cleanup.md)
