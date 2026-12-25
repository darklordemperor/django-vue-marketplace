# Clean architecture

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Can a stock rule run without starting Django?

A maintainer changing the checkout deadline needs to know which code can be tested alone. The dependency rule keeps business decisions independent of frameworks.

[backend/tests/architecture/test_clean_arch_boundaries.py · L29–37](../../backend/tests/architecture/test_clean_arch_boundaries.py#L29-L37)

```python
def test_domain_layers_have_zero_framework_or_outer_layer_imports() -> None:
    """Domain layer must stay pure Python (no Django, DRF, infrastructure, or presentation)."""
    forbidden_prefixes = (
        "django",
        "rest_framework",
        "rest_framework_simplejwt",
        "drf_spectacular",
        "psycopg",
    )
```

The backend suite reads imports from source. A framework import in domain code violates the direction of dependency.

[frontend/scripts/check-architecture.mjs · L55–64](../../frontend/scripts/check-architecture.mjs#L55-L64)

```js
const forbiddenFramework =
  imp === 'vue' ||
  imp.startsWith('vue/') ||
  imp === 'pinia' ||
  imp === 'vue-router' ||
  imp.includes('/core/http') ||
  imp.includes('/data/') ||
  imp.includes('/presentation/') ||
  imp.startsWith('../data') ||
  imp.startsWith('../presentation')
```

The frontend checker looks for dependencies such as Vue inside feature domains. Both checks examine syntax.

## Failure and recovery

Passing import checks cannot prove dynamic calls, raw queries or business behavior. Review wiring and execute the affected workflow too.

## Reference

Both the backend and the frontend follow the same idea: **business rules sit in the middle and know nothing about frameworks**. Frameworks (Django, DRF, Vue, Pinia, HTTP) are plugged in from the outside.

## The dependency rule

Source code dependencies only point **inward**.

```mermaid
flowchart LR
  P["presentation<br/>DRF views / Vue pages"] --> A["application<br/>use cases, DTOs, ports"]
  I["infrastructure / data<br/>ORM, Redis, HTTP, DTO mappers"] --> A
  A --> D["domain<br/>entities, value objects, rules"]
  I --> D
```

| Layer | Backend (`apps/<module>/`) | Frontend (`features/<feature>/`) | May import |
| :--- | :--- | :--- | :--- |
| Domain | `domain/` | `domain/` | Nothing outside the language standard library and `shared_kernel.domain` |
| Application | `application/` | (use cases live in `domain/use-cases/`) | Domain only |
| Infrastructure / Data | `infrastructure/` | `data/` | Domain, application, frameworks |
| Presentation | `presentation/` | `presentation/` | Application (via DI container), domain types |

### Why it matters here

- **Testability**: use cases are tested with in-memory fakes; no database needed for domain tests.
- **Replaceability**: the cache backend is configurable. Replacing the mock payment logic would also require application and contract changes.
- **Module isolation**: a module can later be extracted into its own service because other modules only depend on its ports.

## Backend layers in detail

| Layer | Contains | Example |
| :--- | :--- | :--- |
| `domain/` | Frozen dataclasses, value objects, domain exceptions, repository `Protocol`s | `orders/domain/entities.py` — `SellerSubOrder.advance_fulfillment()` validates transitions |
| `application/` | Use cases (one class, one `execute()`), command/result DTOs, outbound ports | `orders/application/use_cases/place_order.py` — `PlaceOrderUseCase` |
| `infrastructure/` | Django models, ORM ↔ entity mappers, repositories, adapters to other modules, Celery tasks | `orders/infrastructure/persistence/repositories.py` — `DjangoOrderRepository` |
| `presentation/` | DRF `APIView`s, serializers, URLs | `orders/presentation/views.py` — `CheckoutPlaceOrderAPIView` |
| `container.py` | Composition root that wires infrastructure into use cases | `OrdersContainer.place_order_use_case()` |

Transactions are controlled by the application layer through `AbstractUnitOfWork` (`shared_kernel/application/unit_of_work.py`). The concrete `DjangoUnitOfWork` wraps `transaction.atomic()`.

Domain errors (`shared_kernel/domain/exceptions.py`) carry a stable `code` and are mapped to HTTP by `shared_kernel/presentation/exception_handler.py`:

| Domain error | HTTP |
| :--- | :--- |
| `ValidationDomainError` | 400 |
| `AuthenticationDomainError` | 401 |
| `PermissionDeniedDomainError` | 403 |
| `NotFoundDomainError` | 404 |
| `ConflictDomainError` | 409 |

## Frontend layers in detail

| Layer | Contains | Example |
| :--- | :--- | :--- |
| `domain/entities` | TypeScript interfaces in `camelCase` | `catalog/domain/entities/catalog.ts` |
| `domain/repositories` | Repository interfaces | `orders/domain/repositories/order-repository.ts` |
| `domain/use-cases` | Classes that orchestrate repositories | `orders/domain/use-cases/order.use-cases.ts` |
| `data/dto`, `data/mappers` | Wire `snake_case` DTOs and DTO → entity mappers | `catalog/data/mappers/catalog.mapper.ts` |
| `data/datasources`, `data/repositories` | HTTP calls and repository implementations | `catalog/data/repositories/catalog.repository.impl.ts` |
| `presentation/` | Pages, components, Pinia stores, composables | `catalog/presentation/pages/ProductListPage.vue` |

Pages get dependencies from `getContainer()` (`src/core/di/container.ts`), never by importing `data/` directly.

## Automatic enforcement

Run the import checks separately. The Vite build does not invoke the architecture script.

### Backend — `backend/tests/architecture/test_clean_arch_boundaries.py`

Parses every Python file with `ast` and asserts:

1. `domain/` imports no `django`, `rest_framework`, `drf_spectacular`, `psycopg`, and no `application`/`infrastructure`/`presentation`.
2. `application/` imports no `django`, `rest_framework`, `drf_spectacular`, and no `infrastructure`/`presentation`.
3. `presentation/` never imports `infrastructure` or ORM `models`.
4. No module imports another module's `infrastructure` package.

### Frontend — `frontend/scripts/check-architecture.mjs` (`npm run check:architecture`)

1. `features/*/domain/` imports no `vue`, `pinia`, `vue-router`, `core/http`, `data/`, or `presentation/`.
2. `features/*/presentation/` never imports `data/`.

See [testing-and-quality-gates.md](../development/testing-and-quality-gates.md).

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/architecture`. Expect the suite to pass. All four import checks should pass. From `frontend/` also run `npm run check:architecture` and expect zero violations.

Related · [Adding a feature](../development/adding-a-feature.md)

---

Previous · [Domain overview](../concept/domain-overview.md) · Next · [Backend structure](../architecture/backend-structure.md)
