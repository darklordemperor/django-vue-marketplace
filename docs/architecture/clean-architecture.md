# Clean Architecture

[← Docs index](../README.md)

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
- **Replaceability**: swapping the mock payment provider or the cache backend touches only `infrastructure/`.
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

The rules are not just conventions; the build fails when they are broken.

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
