# Redis 8 and Celery 5.7

[← Docs index](../README.md)

Image: `redis:8-alpine` (container `dvm-redis8`, volume `dvm_redis8_data`). One Redis database (`REDIS_URL`, default `redis://127.0.0.1:6380/0`) serves three roles: Django cache, Celery broker, and Celery result backend.

## Cache (read-through with explicit invalidation)

Django's built-in `django.core.cache.backends.redis.RedisCache` is used. Caching lives only in `infrastructure/` repositories, so use cases do not know it exists.

| Key | TTL | Owner | Invalidated when |
| :--- | :--- | :--- | :--- |
| `catalog:active_categories:v1` | 300 s | `DjangoCatalogRepository` | A category is created |
| Facets prefix + category slug | 180 s | `DjangoCatalogRepository` | Products change in that category |
| Public store prefix + store slug | 300 s | `DjangoVendorRepository` | The store is reviewed or updated |

Pattern:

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

A flash sale can get a burst of checkouts. The gate uses Redis atomic counters as a fast first check, and PostgreSQL as the final source of truth.

```mermaid
sequenceDiagram
  participant UC as ClaimFlashSaleQuotaUseCase
  participant DB as flash_sale_items (FOR UPDATE)
  participant R as Redis counter
  UC->>DB: lock active item, read quota_limit and sold_count
  UC->>R: cache.add(key, sold_count) then cache.incr(key, qty)
  alt new total <= quota_limit
    R-->>UC: allowed
    UC->>DB: sold_count += qty (same transaction as checkout)
  else over quota
    UC->>R: cache.decr(key, qty)
    UC-->>UC: raise ConflictDomainError → HTTP 409
  end
```

- `cache.add` seeds the counter from the database only if it does not exist yet (TTL 86,400 s).
- `INCR`/`DECR` are atomic in Redis, so concurrent requests cannot both take the last unit.
- Because the database row is also locked and updated in the checkout transaction, the system stays correct even if Redis is flushed.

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
| `notifications.process_outbox_event` | `apps/notifications/infrastructure/tasks.py` | Turns an outbox event into a notification row |
| `catalog.process_csv_import_job` | `apps/catalog/tasks.py` | Runs a seller CSV import in the background |

### Beat schedule (`CELERY_BEAT_SCHEDULE`)

| Entry | Task | Interval |
| :--- | :--- | :--- |
| `expire-overdue-unpaid-orders-every-60s` | `orders.expire_overdue_orders` | 60 s |

### Running

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run celery -A config worker -l info --pool=solo   # --pool=solo is required on Windows
uv run celery -A config beat -l info
```

Without a worker, the app still works: outbox delivery runs in-process on commit, CSV import runs synchronously in the request, and you can run the expiry sweep with `uv run python manage.py expire_overdue_orders` or the admin "Sweep" button.

Next: [local-environment.md](local-environment.md)
