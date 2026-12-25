# Variant filters

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can a product match filters yet lack the exact variant?

Mali asks for blue shoes in one size. A product can have many SKUs. The catalog page filters products while the buyer eventually orders a specific SKU.

```mermaid
flowchart TD
    A["URL attributes"] --> B["SKU containment tests"] --> C["Distinct product cards"]
```

[backend/apps/catalog/presentation/views.py · L150–155](../../backend/apps/catalog/presentation/views.py#L150-L155)

```python
attr_filters: list[tuple[str, str]] = []
for param_key, param_val in request.query_params.items():
    if param_key.startswith("attr_") and param_val.strip():
        attr_key = param_key.removeprefix("attr_").strip()
        if attr_key:
            attr_filters.append((attr_key, param_val.strip()))
```

The public view collects nonempty parameters beginning with attr_ into key and value pairs. For example, attr_color=blue supplies one condition.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L211–217](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L211-L217)

```python
if criteria.attributes:
    for attr_key, attr_value in criteria.attributes:
        qs = qs.filter(
            skus__is_active=True,
            skus__attributes__contains={attr_key: attr_value},
        )
    qs = qs.distinct()
```

Each pair adds another filter across the SKU relation. Separate joins can match different active variants. Distinct removes repeated products. Price bounds compare the product minimum.

## Failure and recovery

Treat a combination mismatch as a source-inferred risk. Confirm the selected variant and its price in product detail. A useful follow-up fixture would put blue and the desired size on separate variants.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave1`. Expect the suite to pass. Look for the temporary media directory and the storefront filter assertions.

Related · [Product images](../concept/images.md)

---

Previous · [Search and suggestions](../concept/search.md) · Next · [Pages and cursor loading](../concept/pagination.md)
