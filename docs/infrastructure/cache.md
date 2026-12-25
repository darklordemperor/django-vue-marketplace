# Category and facet caching

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Why can a slow reader never overwrite a fresh catalog update?

A facet is a filter choice such as a color. Classic cache-aside deletes a key on write, which leaves a race: a slow reader that queried PostgreSQL *before* the write can store its stale result right *after* the deletion. To prevent stale data from returning, the catalog and vendor repositories use `FreshCache`, which puts a per-group version token inside every cache key and bumps that version only after PostgreSQL commits.

[![Versioned FreshCache prevents a slow reader from overwriting a newer commit](fresh-cache-versioning.jpg)](fresh-cache-versioning.jpg)

```mermaid
flowchart TD
    A["Read current version key"] --> B["Look up prefix:group:version"]
    B -->|Hit| C["Return cached value"]
    B -->|Miss| D["Load from PostgreSQL"] --> E["Store under prefix:group:version with TTL"]
    F["Write commits in PostgreSQL"] --> G["transaction.on_commit: set new version UUID"]
```

[backend/shared_kernel/infrastructure/fresh_cache.py · L24–40](../../backend/shared_kernel/infrastructure/fresh_cache.py#L24-L40)

```python
def get_or_load[T](self, group: str, load: Callable[[], T | None]) -> T | None:
    version = cache.get_or_set(self._version_key(group), self._new_version, timeout=None)
    key = f"{self._prefix}{group}:{version}"
    cached = cast("T | None", cache.get(key))
    if cached is not None:
        return cached
    loaded = load()
    if loaded is not None:
        cache.set(key, loaded, timeout=self._ttl_seconds)
    return loaded

def forget(self, group: str) -> None:
    """Start a new version once the current transaction is saved."""
    transaction.on_commit(
        lambda: cache.set(self._version_key(group), self._new_version(), timeout=None),
        robust=True,
    )
```

If a reader started on version `v1`, a concurrent write commits and bumps the version key to `v2`. When the slow reader finishes and writes to `v1`, nobody reads `v1` anymore and it expires naturally.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L52–62](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L52-L62)

```python
_categories_cache = FreshCache("catalog:active_categories:v2:", ttl_seconds=300)
_facets_cache = FreshCache("catalog:facets:v2:", ttl_seconds=180)

@staticmethod
def _product_queryset() -> models.QuerySet[ProductModel]:
    return ProductModel.objects.select_related("category").prefetch_related("skus", "images")

def _invalidate_facets_cache(self, category_slug: str = "") -> None:
    self._facets_cache.forget("")
    if category_slug:
        self._facets_cache.forget(category_slug)
```

Categories stay cached for 300 seconds, facets for 180 seconds, and public store lookups (`DjangoVendorRepository`) for 300 seconds. Product creation and status updates bump both the global and category-specific facet versions after commit.

## Failure and recovery

Because `forget` uses `transaction.on_commit(..., robust=True)`, a rolled-back write leaves the version unchanged and does not cause unnecessary misses. No request coalescing (singleflight) is implemented for simultaneous misses on a cold version; if Redis is unavailable, errors propagate from the cache backend.

## How to check

From `backend/` with [isolated test services](local-environment.md), run `uv run pytest tests/wave7/test_fresh_cache.py tests/phase4`. Expect both suites to pass, including the race test where a slow reader finishes after a committed write.

Related · [Redis and Celery](redis-and-celery.md) · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [Nightly data retention and batched cleanup](cleanup.md) · Next · [Testing and quality gates](../development/testing-and-quality-gates.md)
