# Adding a feature

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Development

## Which files would a new seller action need?

Imagine adding an store announcement. This is a design exercise. Follow an existing vertical slice from permissions through persistence before choosing a schema.

```mermaid
flowchart TD
    A["Permission and DTO"] --> B["Use case and port"] --> C["Adapter"] --> D["Contract and UI"]
```

[backend/apps/orders/presentation/views.py · L272–282](../../backend/apps/orders/presentation/views.py#L272-L282)

```python
class SellerAdvanceFulfillmentAPIView(APIView):
    """POST /api/v1/orders/seller/sub-orders/<sub_order_id>/fulfillment/."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Advance seller shipment state (processing -> packed -> shipped -> delivered)",
        request=AdvanceFulfillmentRequestSerializer,
        responses={200: SellerSubOrderResponseSerializer},
    )
```

The existing fulfillment endpoint restricts the role and describes its request. A new action also needs record-level ownership tests.

[backend/apps/orders/container.py · L128–136](../../backend/apps/orders/container.py#L128-L136)

```python
def advance_sub_order_fulfillment_use_case() -> AdvanceSubOrderFulfillmentUseCase:
    return AdvanceSubOrderFulfillmentUseCase(
        uow=DjangoUnitOfWork(),
        order_repo=DjangoOrderRepository(),
        vendor_port=OrderVendorAdapter(),
        payout_port=OrderPayoutAdapter(),
        dispute_repo=DjangoDisputeRepository(),
        notification_port=OrderNotificationAdapter(),
    )
```

The module container connects the use case to persistence and neighboring modules. Keep concrete imports here or in adapters.

## Failure and recovery

A type-safe UI can still expose another store’s data if the ownership check is missing. Test denial, invalid input and repeat submissions before regenerating a changed API contract.

## Reference

This walks through adding a feature from the inside out, using a hypothetical "seller store announcement" in the `vendors` module as the example. Follow the same order for any feature.

## Backend

### 1. Domain (`apps/vendors/domain/`)

- Add or extend an entity/value object as a frozen dataclass.
- Put business rules in methods (e.g. `Announcement.ensure_valid_window()`).
- Raise `shared_kernel.domain.exceptions` errors (`ValidationDomainError`, `ConflictDomainError`, ...).
- Add methods to the repository `Protocol` in `domain/repositories.py`.
- **No Django imports.**

### 2. Application (`apps/vendors/application/`)

- Add a command/result DTO in `dto.py`.
- Add a use case class with `__init__(*, uow, repo, ...ports)` and a single `execute()`.
- If you need another module, declare a `Protocol` in `ports.py`; do not import that module.
- Wrap writes in `with self._uow:`.

### 3. Infrastructure (`apps/vendors/infrastructure/`)

- Add the ORM model in `persistence/models.py` (inherit `UUIDv7TimestampedModel`, set `db_table`, add constraints and indexes).
- Re-export it in `apps/vendors/models.py`.
- Implement the repository methods and ORM ↔ entity mapping.
- For another module, implement the port in `adapters/module_adapters.py` by calling that module's container (lazy import inside the method).
- Run `uv run python manage.py makemigrations vendors` and `migrate`.

### 4. Composition (`apps/vendors/container.py`)

Add a static factory that wires the repository, adapters, and `DjangoUnitOfWork()` into the use case.

### 5. Presentation (`apps/vendors/presentation/`)

- Request and response serializers in `serializers.py`.
- A thin `APIView` with `permission_classes` and `@extend_schema(...)`:
  validate → call the container use case → return the serialized result.
- Register the route in `urls.py`.

### 6. Tests

- Use case test with in-memory fakes (fast, no DB).
- API integration test with `APIClient` under `tests/<wave>/`.
- Run `ruff`, `mypy`, `pytest`, then `spectacular --validate --file openapi.yaml`.

## Frontend

### 7. Types

Run `npm run generate:api-types` so `openapi.generated.ts` includes the new endpoint.

### 8. Domain (`features/vendors/domain/`)

- Add the entity interface (`camelCase`) in `entities/`.
- Add the method to the repository interface in `repositories/`.
- Optionally add a use case class in `use-cases/`.
- **No Vue, Pinia, router, or HTTP imports.**

### 9. Data (`features/vendors/data/`)

- Add the `snake_case` DTO, the mapper, the datasource call, and implement the repository method.

### 10. DI (`src/core/di/container.ts`)

Register a new repository or use case if you created one. Update test doubles that implement the interface.

### 11. Presentation (`features/vendors/presentation/` or a portal feature)

- Build the component with design-system components (`BaseCard`, `BaseButton`, ...) and semantic Tailwind tokens only.
- Get dependencies with `getContainer()`. Never import from `data/`.
- Handle loading, error (`AppError`), and empty states.

### 12. Verify

```powershell
npm run check:architecture; npm run type-check; npm run test:unit; npm run build
```

Then check it in the browser for each relevant role, and update the docs and [TASK_LOG.md](../TASK_LOG.md).

## Checklist

- [ ] Domain has no framework imports
- [ ] Use case has a fake-based test
- [ ] Cross-module access goes through a port and container
- [ ] Money is integer satang
- [ ] Concurrent writes use row locks or atomic counters where needed
- [ ] OpenAPI regenerated and frontend types synced
- [ ] All quality gates pass
- [ ] Docs and TASK_LOG updated

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/architecture`. Expect the suite to pass. All four import checks should pass. From `frontend/` also run `npm run check:architecture` and expect zero violations.

Related · [Clean architecture](../architecture/clean-architecture.md)

---

Previous · [Concurrent load and speed testing](load-testing.md) · Next · [Journey index](../concepts.md)
