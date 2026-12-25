# Django + Vue 3 multi-vendor marketplace

**English** · [ภาษาไทย](README.th.md)

A buyer checks out once. Each shop packs its own shipment, earns a credit on delivery and can respond to a return. This learning project simulates payments, or uses Stripe in test mode, and records seller settlements internally.

[![A cart with a kettle and shoes splits into two shop orders](docs/concept/split-order.png)](docs/concepts.md)

[Follow one purchase](docs/concepts.md) · [Quick start](#quick-start) · [Learning guides](#learning-guides) · [REST API](docs/api/api-reference.md) · [Task log](docs/TASK_LOG.md)

## Project concept

| Question | Where to look |
| --- | --- |
| Who gets the last item? | [Stock locks](docs/concept/stock.md) and [15-minute holds](docs/concept/expiry.md) |
| Can I retry after a timeout? | [Checkout keys](docs/concept/retries.md) and [payment attempts](docs/concept/payments.md) |
| Why does a shop earn less than the price? | [Discounts](docs/concept/coupons.md), [commission](docs/concept/payouts.md) and [returns](docs/concept/disputes.md) |

Customers browse, order and review. Approved sellers manage listings and fulfillment in Seller Studio. Staff can inspect selected administrative views. Platform admins also approve stores, resolve disputes and settle withdrawals.

## Infrastructure topology

[![Host browser and Vite proxy connected to Django, PostgreSQL and Redis with optional Celery processes](docs/architecture/system-overview.svg)](docs/architecture/system-overview.svg)

## Repository structure

| Location | Responsibility |
| --- | --- |
| [frontend/src](frontend/src) | Vue 3.5, Pinia, Vue Router, TypeScript 5.8 and Tailwind 4. Vite 6 serves the local app. |
| [backend/apps](backend/apps) | Ten Django 6.1 modules in one application. DRF views call use cases through containers. |
| [backend/shared_kernel](backend/shared_kernel) | Shared errors, identifiers, health endpoint and database transaction adapter |
| [backend/config](backend/config) | Settings, routes and Celery configuration |
| [compose.yaml](compose.yaml) | PostgreSQL 18 and Redis 8 with named local volumes |
| [compose.prod.yaml](compose.prod.yaml) | The whole app on a server: web, API, worker, Beat and both data stores |
| [docs](docs/README.md) | Guides, diagrams, reference material and backlog |

Checkout shares a PostgreSQL transaction across modules. Redis cache and quota changes are separate. Celery 5.7 sends emails and refunds, imports CSV files, delivers notifications and expires unpaid orders. Local settings run these tasks inside the web process.

## Quick start

Use Docker Compose v2, Python 3.14 with uv, and Node with npm (reviewed with Node 24). Start in a fresh checkout with unused local ports and isolated data volumes. Follow [environment settings](docs/infrastructure/local-environment.md) before starting. Set private local values for `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD`. Keep development auto-login limited to demo accounts.

```powershell
# Repository root, PowerShell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# Configure .env before continuing
docker compose config -q
docker compose up -d --wait
Set-Location backend
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py runserver 8000
```

```powershell
# Second terminal from repository root
Set-Location frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open [the store](http://127.0.0.1:5173/), [database health](http://127.0.0.1:8000/health/) or [Swagger UI](http://127.0.0.1:8000/api/docs/). The [schema](backend/openapi.yaml) covers the versioned API. The frontend admin portal uses port 5173. Django admin uses 8000.

**Demo data can erase existing records.** The [seeder](backend/apps/catalog/management/commands/seed_demo_marketplace.py#L127-L139) can flush a partially populated database and clear the cache even without a reset flag. Only use the [demo setup](docs/infrastructure/local-environment.md#first-time-setup) on disposable services. Start a [worker and Beat](docs/infrastructure/redis-and-celery.md#running) in separate terminals for scheduled cleanup.

## Verification suite

Use disposable services. In `backend/` run `uv run ruff check .`, `uv run mypy .` and `uv run pytest`. In `frontend/` run `npm run check:architecture`, `npm run type-check`, `npm run test:unit` and `npm run build`. See [browser prerequisites](docs/development/testing-and-quality-gates.md) and [observed results](docs/TASK_LOG.md). [GitHub Actions](.github/workflows/ci.yml) runs the same checks on every push.

## Learning guides

Start with the [business walkthrough](docs/concepts.md) or open a specific implementation question below.

| Area | Guides |
| --- | --- |
| Marketplace | [Domain overview](docs/concept/domain-overview.md) · [Account credentials](docs/concept/credentials.md) · [Sign-in and token renewal](docs/concept/session.md) · [Store approval and ownership](docs/concept/vendor-approval.md) |
| Marketplace | [Search and suggestions](docs/concept/search.md) · [Variant filters](docs/concept/filters.md) · [Pages and cursor loading](docs/concept/pagination.md) · [Product images](docs/concept/images.md) |
| Marketplace | [Editing a product](docs/concept/product-editing.md) · [Seller CSV imports](docs/concept/csv-import.md) · [Wishlist restock alerts](docs/concept/wishlist.md) · [Guest cart and sign-in](docs/concept/cart.md) · [Saved addresses](docs/concept/addresses.md) · [Shop details and shipping fees](docs/concept/shipping.md) |
| Marketplace | [Atomic checkout](docs/concept/checkout.md) · [Duplicate checkout requests](docs/concept/retries.md) · [Stock reservations and locks](docs/concept/stock.md) · [Many requests at once](docs/concept/concurrency.md) · [Coupon allocation](docs/concept/coupons.md) |
| Marketplace | [Flash sale quotas](docs/concept/flash-sales.md) · [Mock payment attempts](docs/concept/payments.md) · [Order and shipment states](docs/concept/state-machines.md) · [Unpaid order expiry](docs/concept/expiry.md) |
| Marketplace | [Cancellation and refunds](docs/concept/refunds.md) · [Verified purchase reviews](docs/concept/reviews.md) · [Returns and disputes](docs/concept/disputes.md) · [Commission and payouts](docs/concept/payouts.md) |
| Marketplace | [Notification delivery](docs/concept/inbox.md) · [Order notification emails](docs/concept/order-emails.md) · [Unread messages](docs/concept/notification-bell.md) · [Marketplace analytics](docs/concept/analytics.md) · [Admin history](docs/concept/admin-history.md) |
| Architecture | [Clean architecture](docs/architecture/clean-architecture.md) · [Backend structure](docs/architecture/backend-structure.md) · [Cross-module communication](docs/architecture/cross-module-communication.md) · [Frontend structure](docs/architecture/frontend-structure.md) |
| Architecture | [Route loading and guards](docs/architecture/navigation.md) · [Display and accessibility](docs/architecture/display.md) · [Keyboard selection](docs/architecture/keyboard.md) · [Infinite scroll](docs/architecture/infinite-scroll.md) |
| Architecture | [Shared cart state](docs/architecture/cart-state.md) |
| API | [REST API reference](docs/api/api-reference.md) · [Schema and TypeScript drift](docs/api/contracts.md) · [HTTP errors and recovery](docs/api/errors.md) |
| Infrastructure | [Local infrastructure](docs/infrastructure/infra-overview.md) · [Health checks and diagnosis](docs/infrastructure/health.md) · [Local environment](docs/infrastructure/local-environment.md) · [Production](docs/infrastructure/production.md) · [Automated backups](docs/infrastructure/backups.md) |
| Infrastructure | [PostgreSQL schema](docs/infrastructure/postgresql.md) · [Database timeouts](docs/infrastructure/database-timeouts.md) · [Catalog query cost](docs/infrastructure/query-cost.md) · [Redis and Celery](docs/infrastructure/redis-and-celery.md) · [Nightly cleanup](docs/infrastructure/cleanup.md) · [Category and facet caching](docs/infrastructure/cache.md) |
| Development | [Testing and quality gates](docs/development/testing-and-quality-gates.md) · [Load and speed testing](docs/development/load-testing.md) · [Adding a feature](docs/development/adding-a-feature.md) |

## Known limitations

Only test card payments are possible. Seller withdrawals are recorded, but no money is sent to a bank. Shipping fees are one amount per shop, without weight, distance or a courier’s tracking. Daily verified backups are stored locally in `BACKUP_DIR`; copying backups to another machine and point-in-time recovery between daily dumps are not included. The [review findings](docs/concepts.md#operational-checks) distinguish observed failures from risks inferred from source.
