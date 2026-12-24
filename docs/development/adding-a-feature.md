# Adding a Feature (Recipe)

[← Docs index](../README.md)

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
