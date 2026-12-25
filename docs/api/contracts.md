# Schema and TypeScript drift

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · API

## Can a green contract test miss a changed field?

A maintainer renames a response field. There are three artifacts to compare, the live Django schema, its YAML snapshot and the generated TypeScript declarations.

```mermaid
flowchart TD
    A["DRF schema"] --> B["Tracked YAML"] --> C["Generated types"] --> D["Handwritten DTO"]
```

[backend/tests/wave3/test_wave3_cursor_notifications_openapi.py · L128–133](../../backend/tests/wave3/test_wave3_cursor_notifications_openapi.py#L128-L133)

```python
"""Task 10: Ensure backend/openapi.yaml stays strictly in sync with drf-spectacular."""
schema_path = Path(__file__).resolve().parent.parent.parent / "openapi.yaml"
assert schema_path.is_file(), "Run `manage.py spectacular --file openapi.yaml` first."
buf = StringIO()
call_command("spectacular", stdout=buf)
assert schema_path.read_text(encoding="utf-8").strip() == buf.getvalue().strip()
```

The backend compares schema text. A mismatch requires examining the actual endpoint change before updating the snapshot.

[frontend/src/core/api/openapi-contract.spec.ts · L17–25](../../frontend/src/core/api/openapi-contract.spec.ts#L17-L25)

```ts
type AssertAssignable<TSub, TSuper> = TSub extends TSuper ? true : false

describe('OpenAPI -> TypeScript Contract Alignment (Task 10)', () => {
  it('guarantees frontend DTOs remain strictly compatible with backend/openapi.yaml schemas', () => {
    const checks = {
      productSummary: true as AssertAssignable<
        components['schemas']['ProductSummaryResponse'],
        ProductSummaryResponseDto
      >,
```

The frontend declares a conditional assignability type but casts literal true values. The runtime assertion sees those booleans. It does not parse responses or independently prove every DTO matches.

## Failure and recovery

For a read-only comparison generate both artifacts in a temporary directory. Compare [YAML](../../backend/openapi.yaml) and [TypeScript](../../frontend/src/core/api/openapi.generated.ts) with the tracked files. A proposed stronger check would require the inferred type to extend true.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3`. Expect the suite to pass. Inspect the distinct checks for cursor continuation, rollback and schema equality.

Related · [REST API reference](../api/api-reference.md)

---

Previous · [REST API reference](../api/api-reference.md) · Next · [HTTP errors and recovery](../api/errors.md)
