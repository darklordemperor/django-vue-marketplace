# Testing and quality gates

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Development

## What does a passing suite establish?

A reviewer wants to know whether a green test proves that Redis processed a flash sale. Start by separating substitutes from live dependencies.

```mermaid
flowchart TD
    A["Isolated services"] --> B["Backend and UI checks"] --> C["Browser journey"]
```

[backend/config/settings/test.py · L14–24](../../backend/config/settings/test.py#L14-L24)

```python
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dvm-test-cache",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
```

The fast password hasher and local cache are test substitutions. Eager Celery runs work in the caller. PostgreSQL is still required.

[backend/tests/phase4/test_phase4_expiry_cache_and_analytics.py · L19–22](../../backend/tests/phase4/test_phase4_expiry_cache_and_analytics.py#L19-L22)

```python
def test_live_redis8_container_ping() -> None:
    """Verify the configured Redis 8 broker/cache container responds to PING."""
    client = redis.Redis.from_url(settings.REDIS_URL)
    assert client.ping() is True
```

The Redis connectivity test builds a client directly. A successful ping says nothing about competing reservations or background delivery.

## Failure and recovery

Run the browser test against an isolated seeded store. The [CI workflow](../../.github/workflows/ci.yml) runs all of these on every push to `develop` or `main` and on every pull request. It also builds and starts the [production images](../infrastructure/production.md).

A second workflow, [Package security](../../.github/workflows/security.yml), compares the installed packages with lists of known security problems, every Monday and when a lock file changes. Packages that reach buyers must have none. [Dependabot](../../.github/dependabot.yml) opens the pull requests that update them.

## Reference

These are local checks. Schema generation writes tracked files and is only needed when updating the contract. Results for each task are recorded in [TASK_LOG.md](../TASK_LOG.md).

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
| `wave6/` | Order pages, refunds after partial cancel, returned promotions, login hardening, account recovery, background jobs, Stripe against a local stand-in, logs and metrics, many requests at once |
| `wave7/` | Order notification emails, `FreshCache` versioned invalidation, batched nightly cleanup, PostgreSQL timeouts and 503 busy responses, payout approval balance re-check |

Use a separate PostgreSQL 18 instance with database creation privileges and a dedicated Redis 8 instance. For Playwright, first migrate and seed an isolated development stack, enable the demo buyer shortcut and start Django and Vite on their documented ports. The browser test creates an order and pays it.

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
| `core/api/openapi-contract.spec.ts` | Selected DTO type assertions with [limited runtime coverage](../api/contracts.md) |
| `core/router/guards.spec.ts` | Auth/role redirects, back-button after role switch |
| `core/layouts/StorefrontLayout.spec.ts` | Cart badge and role-based header |
| `core/design-system/BaseSelect.spec.ts` | Custom select behaviour |
| `core/theme/useTheme.spec.ts` | Light/dark toggle |
| `core/i18n/i18n.spec.ts` | Thai/English switch, server messages, values kept in every translation |
| `features/auth/...` | Auth mapper and store |
| `features/cart/...` | Cart store |
| `features/catalog/...` | Mappers, live-search race handling, `useCountdown` |
| `features/orders/...` | Order mapper |
| `features/seller/...` | CSV import progress, what a suspended shop sees |

### Browser tests (`frontend/e2e/`)

| File | Journey |
| :--- | :--- |
| `marketplace.spec.ts` | Browse, cart, checkout, pay, notification |
| `account-recovery.spec.ts` | Sign up, confirm email, reset password. Needs `EMAIL_FILE_PATH` and the same folder in `E2E_MAIL_DIR` |
| `seller-csv-import.spec.ts` | Import a CSV in the background |
| `language.spec.ts` | Use the shop in Thai |
| `edit-product.spec.ts` | Edit a product, and refuse an edit from an old page |
| `delivery.spec.ts` | Pay for shipping, confirm the parcel, release the seller’s money |
| `card-payment.spec.ts` | Pay on the provider page and get a refund. Only runs with `E2E_PAYMENT_PROVIDER=stripe` and the stand-in, as in the CI file |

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

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [Category and facet caching](../infrastructure/cache.md) · Next · [Concurrent load and speed testing](load-testing.md)
