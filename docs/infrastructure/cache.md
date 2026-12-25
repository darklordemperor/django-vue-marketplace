# Category and facet caching

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Why might a filter briefly disagree with the catalog?

A facet is a filter choice such as a color. The catalog caches choices by category so repeated browsing can avoid rebuilding them from variants.

```mermaid
flowchart TD
    A["Read key"] --> B["On miss query database"] --> C["Save with expiry"]
```

[backend/apps/catalog/infrastructure/persistence/repositories.py · L91–101](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L91-L101)

```python
def list_active_categories(self) -> tuple[Category, ...]:
    cached: tuple[Category, ...] | None = cache.get(self.ACTIVE_CATEGORIES_CACHE_KEY)
    if cached is not None:
        return cached
    qs = CategoryModel.objects.filter(is_active=True).order_by("name")
    categories = tuple(CatalogMapper.category_to_domain(rec) for rec in qs)
    cache.set(
        self.ACTIVE_CATEGORIES_CACHE_KEY,
        categories,
        timeout=self.ACTIVE_CATEGORIES_TTL_SECONDS,
    )
```

An empty collection can still be a cache hit. Categories live for 300 seconds. Category creation deletes their shared key.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L60–63](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L60-L63)

```python
def _invalidate_facets_cache(self, category_slug: str = "") -> None:
    cache.delete(f"{self.FACETS_CACHE_PREFIX}")
    if category_slug:
        cache.delete(f"{self.FACETS_CACHE_PREFIX}{category_slug}")
```

Product creation and status updates invalidate both general and category-specific facet keys. Facets expire after 180 seconds. Store lookups use a separate 300-second slug key.

## Failure and recovery

Deletion occurs during writes. A concurrent reader may repopulate before commit. No request coalescing was found for simultaneous misses. Recheck after expiry and compare the underlying active products.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [Redis and Celery](../infrastructure/redis-and-celery.md) · Next · [Testing and quality gates](../development/testing-and-quality-gates.md)
