# Pages and cursor loading

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why does Load More change the sort order?

Mali switches from numbered pages to a continuous product list. A cursor is the last product ID already returned. It gives the database a place to resume.

```mermaid
flowchart TD
    A["First slice"] --> B["Last visible UUID"] --> C["Lower IDs only"]
```

[backend/apps/catalog/infrastructure/persistence/repositories.py · L243–252](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L243-L252)

```python
if has_search and criteria.ordering == "newest":
    qs = qs.order_by("-trgm_sim", "-search_rank", "-created_at", "-id")
else:
    order_field = ordering_map.get(criteria.ordering, "-created_at")
    qs = qs.order_by(order_field, "-id")

total = qs.count()
sliced = qs[offset : offset + limit]
page_rows = tuple(CatalogMapper.product_to_domain(rec) for rec in sliced)
return page_rows, total
```

The numbered path can rank by relevance or sort field, counts matches and slices by offset. An insert can move page boundaries.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L282–288](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L282-L288)

```python
if cursor_id is not None:
    qs = qs.filter(id__lt=cursor_id)

rows = list(qs.order_by("-id")[: limit + 1])
has_more = len(rows) > limit
page_models = rows[:limit]
next_cursor = str(page_models[-1].id) if has_more and page_models else None
```

Cursor mode orders by descending UUID, fetches one extra record and emits a continuation only when more exist. It trades arbitrary page jumps for a simpler range query.

## Failure and recovery

Changing filters requires a fresh first slice. Neither path freezes prices or eligibility across requests. A plan observed in a fixture need not match a larger deployment.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3`. Expect the suite to pass. Inspect the distinct checks for cursor continuation, rollback and schema equality.

Related · [REST API reference](../api/api-reference.md)

---

Previous · [Variant filters](../concept/filters.md) · Next · [Infinite scroll](../architecture/infinite-scroll.md)
