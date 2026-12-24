# Testing and Quality Gates

[← Docs index](../README.md)

Every change must pass all gates below before it is considered done. Results for each task are recorded in [TASK_LOG.md](../TASK_LOG.md).

## Backend

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run ruff check .                                              # lint + import order
uv run mypy .                                                    # strict typing (disallow_untyped_defs)
uv run python manage.py spectacular --validate --file openapi.yaml  # OpenAPI schema is valid
uv run pytest                                                    # all suites
```

| Tool | Config (`pyproject.toml`) |
| :--- | :--- |
| ruff | `target-version = "py314"`, `line-length = 100`, rules `E F I B UP SIM`, migrations excluded |
| mypy | `disallow_untyped_defs`, `check_untyped_defs`, `warn_return_any`, migrations excluded |
| pytest | `DJANGO_SETTINGS_MODULE = config.settings.test`, `testpaths = ["tests"]` |

### Test suites (`backend/tests/`)

| Folder | Covers |
| :--- | :--- |
| `architecture/` | AST Clean Architecture boundary rules (4 tests) |
| `accounts/` | Domain/use cases with in-memory fakes, auth API integration |
| `phase2/` | Vendors, catalog, inventory domain and API, query-count assertions |
| `phase3/` | Checkout splitting, stock reservation, payments, refunds |
| `phase4/` | Reservation expiry, cache, analytics, 1,000-product scale seeder |
| `wave1/` | Media upload, facets, public storefront |
| `wave2/` | Reviews, coupons, addresses, partial cancel |
| `wave3/` | Cursor pagination, outbox notifications, OpenAPI |
| `wave4/` | Trigram autocomplete, wishlist back-in-stock alerts |
| `wave5/` | CSV import/export, payout ledger, RMA disputes, flash-sale quota |

Tests run against the real PostgreSQL 18 and Redis 8 containers, so start Docker first.

## Frontend

```powershell
Set-Location C:\projects\django-vue-marketplace\frontend
npm run check:architecture    # Clean Architecture import rules
npm run generate:api-types    # regenerate types from backend/openapi.yaml
npm run type-check            # vue-tsc --build --force
npm run test:unit             # Vitest (jsdom)
npm run build                 # vue-tsc + vite build
npm run test:e2e              # Playwright (first time: npx playwright install chromium)
```

### Unit test files

| File | Covers |
| :--- | :--- |
| `core/api/openapi-contract.spec.ts` | Generated API types match DTOs |
| `core/router/guards.spec.ts` | Auth/role redirects, back-button after role switch |
| `core/layouts/StorefrontLayout.spec.ts` | Cart badge and role-based header |
| `core/design-system/BaseSelect.spec.ts` | Custom select behaviour |
| `core/theme/useTheme.spec.ts` | Light/dark toggle |
| `features/auth/...` | Auth mapper and store |
| `features/cart/...` | Cart store |
| `features/catalog/...` | Mappers, live-search race handling, `useCountdown` |
| `features/orders/...` | Order mapper |

## Recommended order

1. `ruff` → `mypy` → `pytest` (fast feedback first, slow tests last).
2. `spectacular` → `generate:api-types` whenever the API changes.
3. `check:architecture` → `type-check` → `test:unit` → `build`.
4. Manual or Playwright check in the browser.

## Definition of done

- All gates above are green.
- New behaviour has a test (use case test with fakes, or API integration test).
- Docs in this folder are updated if structure, endpoints, or infrastructure changed.
- An entry is appended to [TASK_LOG.md](../TASK_LOG.md).
