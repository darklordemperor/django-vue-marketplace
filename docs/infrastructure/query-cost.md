# Catalog query cost

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Does showing twenty products need twenty extra queries?

Each product has a category, variants and images. Fetching each relation separately per card creates the N+1 problem, where list size multiplies database round trips.

```mermaid
flowchart TD
    A["One product query"] --> B["Prefetch related sets"] --> C["Render page"]
```

[backend/apps/catalog/infrastructure/persistence/repositories.py · L56–58](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L56-L58)

```python
@staticmethod
def _product_queryset() -> models.QuerySet[ProductModel]:
    return ProductModel.objects.select_related("category").prefetch_related("skus", "images")
```

The ORM joins a single-valued category and batches the two collections. This limits round trips but still materializes related rows.

[backend/tests/phase4/test_scale_seeder.py · L19–25](../../backend/tests/phase4/test_scale_seeder.py#L19-L25)

```python
# Constant 6 SQL queries across 24-item catalog pages:
# count, products+category, skus prefetch, images prefetch, vendors batch, inventory batch.
with django_assert_num_queries(6):  # type: ignore[operator]
    res = client.get("/api/v1/catalog/products/?page=1&page_size=24&ordering=price_asc")

assert res.status_code == 200
body = res.json()
```

The fixture asserts six queries for a particular request. The test name still mentions five. Treat the executable assertion as the budget for this scenario.

## Failure and recovery

More variants still cost memory. Different filters, authentication or cache conditions may change the count. Inspect plans separately from request counts.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [PostgreSQL schema](../infrastructure/postgresql.md) · Next · [Redis and Celery](../infrastructure/redis-and-celery.md)
