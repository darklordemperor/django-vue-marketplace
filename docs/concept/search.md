# Search and suggestions

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What if Mali types faster than the results arrive?

Searching for a kettle can start several requests. Debouncing waits 300 milliseconds for a pause. The main list also tracks which request started last.

```mermaid
flowchart TD
    A["Typed query"] --> B["Debounced term"] --> C["Ranked matches"] --> D["Latest list"]
```

[frontend/src/features/catalog/presentation/pages/ProductListPage.vue · L205–215](../../frontend/src/features/catalog/presentation/pages/ProductListPage.vue#L205-L215)

```ts
    if (requestId !== latestRequestId) return
    paged.value = result
  }
} catch (err) {
  if (requestId !== latestRequestId) return
  errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to load marketplace items.')
} finally {
  if (requestId === latestRequestId) {
    isLoading.value = false
  }
}
```

A late list result cannot replace a newer one. The guard also protects loading and error state. It does not cancel server work.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L196–206](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L196-L206)

```python
vector = SearchVector("name", weight="A") + SearchVector("description", weight="B")
query = SearchQuery(term, search_type="websearch")
annotated = qs.annotate(
    search_rank=SearchRank(vector, query),
    trgm_sim=TrigramWordSimilarity(term, "name"),
).filter(
    models.Q(name__icontains=term)
    | models.Q(description__icontains=term)
    | models.Q(search_rank__gt=0.01)
    | models.Q(trgm_sim__gte=0.35)
)
```

PostgreSQL weighs names above descriptions and adds trigram similarity, a measure of shared character fragments. Suggestions use a separate query capped at 12, with six requested by Vue.

## Failure and recovery

Autocomplete and Load More have separate update paths without that same sequence check. Slow responses can arrive out of order. Use arrow keys and Enter and confirm the selected product slug in the URL.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave4`. Expect the suite to pass. Compare the typo query with the zero-stock alert fixture.

Related · [Wishlist restock alerts](../concept/wishlist.md)

---

Previous · [Store approval and ownership](../concept/vendor-approval.md) · Next · [Variant filters](../concept/filters.md)
