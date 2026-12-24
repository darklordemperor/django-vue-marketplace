# Django + Vue 3 Multi-Vendor Marketplace

A **Multi-Vendor E-Commerce Modular Monolith** built with strict **Clean Architecture** across **Django 6.1 + DRF + PostgreSQL 18 + Redis 8 / Celery 5.7** (`backend/`) and **Vue 3.5 + TypeScript + Tailwind CSS v4** (`frontend/`), styled with the **Anodized Studio** light/dark design system.

---

## Documentation Hub (`docs/`)

Detailed reference guides are organized by topic inside [`docs/`](docs/README.md):

| Topic | Documents | Summary |
| :--- | :--- | :--- |
| **Concept & Domain** | [Domain Overview](docs/concept/domain-overview.md) · [Lifecycles & State Machines](docs/concept/state-machines.md) | Business domain, 4 RBAC roles, 10 bounded contexts, multi-vendor checkout, RMA disputes, payouts, and flash sales |
| **Architecture** | [Clean Architecture](docs/architecture/clean-architecture.md) · [Backend Structure](docs/architecture/backend-structure.md) · [Frontend Structure](docs/architecture/frontend-structure.md) · [Cross-Module Communication](docs/architecture/cross-module-communication.md) | Layering & AST boundary tests, Django module layout, Vue feature-first layout, DI containers, ports/adapters, and transactional outbox |
| **Infrastructure** | [Infrastructure Overview](docs/infrastructure/infra-overview.md) · [PostgreSQL 18](docs/infrastructure/postgresql.md) · [Redis 8 & Celery 5.7](docs/infrastructure/redis-and-celery.md) · [Local Environment](docs/infrastructure/local-environment.md) | Modular monolith topology, UUIDv7/JSONB+GIN/`pg_trgm`/`SELECT FOR UPDATE`, cache keys, flash-sale quota gate, Celery Beat, Docker Compose |
| **API Reference** | [REST API Reference](docs/api/api-reference.md) | All `/api/v1/*` endpoints grouped by module, JWT auth, error envelope, and OpenAPI → TypeScript sync |
| **Development** | [Testing & Quality Gates](docs/development/testing-and-quality-gates.md) · [Adding a Feature](docs/development/adding-a-feature.md) | `ruff`, `mypy`, `pytest`, `check:architecture`, `vue-tsc`, Vitest, Playwright, and end-to-end feature recipe |
| **History & Roadmap** | [Task Log](docs/TASK_LOG.md) | Chronological log of Phases 1–4, UI/UX fixes, Waves 1–5 (Tasks 1–16), verification outputs, and upcoming Tasks 17–20 |

---

## Project Concept

The platform models a **multi-vendor marketplace** where independent sellers run approved storefronts, buyers check out a single cart containing items from multiple stores, and the platform mediates fulfillment, commissions, payouts, and disputes:

- **4 Roles (`RBAC`)**: `customer` (Storefront, Cart, Checkout, Orders, Wishlist, Reviews, RMA Disputes), `seller` (Tenant-isolated Seller Studio: Products/SKUs, Bulk CSV Import/Export, Stock Ledger, Shipments, Escrow Wallet & Payouts), `staff` (Read-only moderation & analytics), and `admin` (Platform Control Center: GMV analytics, Store approvals, Categories, Coupons, Payout settlements, RMA mediation, Flash Sales).
- **Exact Money & Concurrency**: All currency values use integer satang (`1 THB = 100 satang`) in `BigIntegerField`, stock reservations lock rows in deterministic sorted order (`SELECT ... FOR UPDATE`), flash sales enforce atomic Redis + PostgreSQL quota caps, and seller payouts use a double-entry ledger (`500 bps` = 5% platform fee).

See [Domain Overview](docs/concept/domain-overview.md) and [Lifecycles & State Machines](docs/concept/state-machines.md) for full details.

---

## Architecture & Repository Structure

```text
django-vue-marketplace/
├── compose.yaml                  # PostgreSQL 18 (127.0.0.1:5434) + Redis 8 (127.0.0.1:6380)
├── backend/                      # Django 6.1 + DRF + Celery 5.7 (Python 3.14 / uv)
│   ├── config/                   # Settings (base/local/test), root URLs, Celery bootstrap
│   ├── shared_kernel/            # DomainError hierarchy, AbstractUnitOfWork, UUIDv7 model base
│   ├── apps/                     # 10 isolated bounded contexts (Clean Architecture layers)
│   │   ├── accounts/             # JWT auth, RBAC permissions, shipping addresses
│   │   ├── vendors/              # Store onboarding, admin approval, cached public store
│   │   ├── catalog/              # Products, JSONB SKUs, pg_trgm search, wishlist, CSV, flash sales
│   │   ├── inventory/            # Row-locked stock, movement ledger, TTL reservations
│   │   ├── cart/                 # Server cart & guest cart merge
│   │   ├── orders/               # Atomic split checkout, fulfillment, coupons, RMA disputes, analytics
│   │   ├── payments/             # Idempotent mock payments & full/partial refunds
│   │   ├── payouts/              # 5% commission double-entry ledger & seller payout settlements
│   │   ├── reviews/              # Verified-purchase product reviews
│   │   └── notifications/        # Transactional outbox & in-app notification feed
│   ├── tests/                    # AST boundary tests + Phases 1–4 & Waves 1–5 integration suites
│   └── openapi.yaml              # Validated OpenAPI 3 schema
├── frontend/                     # Vue 3.5 + TypeScript 5.8 + Vite 6 + Tailwind CSS v4
│   ├── src/core/                 # Design system, DI container, HTTP JWT client, router guards, layouts
│   ├── src/features/             # Feature-first modules (domain / data / presentation)
│   ├── scripts/check-architecture.mjs  # Automated Clean Architecture import checker
│   └── e2e/                      # Playwright end-to-end specs
└── docs/                         # Topic-organized architecture, infra, API, and task logs
```

### Enforced Clean Architecture Rules
- **Backend** (`backend/tests/architecture/test_clean_arch_boundaries.py`): `domain/` has zero Django/DRF/infrastructure imports; `application/` has zero Django/DRF/infrastructure imports; `presentation/` never imports `infrastructure` or ORM `models`; zero cross-module `.infrastructure` imports (modules communicate strictly via `Protocol` ports and `Container` facades).
- **Frontend** (`frontend/scripts/check-architecture.mjs`): `features/*/domain/` has zero Vue/Pinia/Router/HTTP/`data`/`presentation` imports; `features/*/presentation/` never imports `data/`.

---

## Infrastructure Topology

```mermaid
flowchart LR
  Browser["Browser"] -->|http://127.0.0.1:5173| Vite["Vite Dev Server (Vue 3 SPA)"]
  Vite -->|proxy /api, /media| Django["Django 6.1 + DRF (127.0.0.1:8000)"]
  Django -->|psycopg 3| PG[("PostgreSQL 18 (127.0.0.1:5434)")]
  Django -->|cache + flash quota| Redis[("Redis 8 (127.0.0.1:6380)")]
  Worker["Celery Worker + Beat"] --> Redis
  Worker --> PG
```

- **Style**: **Modular Monolith** — single deployable with strict module boundaries, enabling single-transaction atomic checkouts across modules while preserving clean extraction seams.
- **Database**: PostgreSQL 18 (`uuidv7()`, `timestamptz`, `JSONB` + `GIN`, `pg_trgm` typo tolerance, `tsvector` full-text search, `SELECT ... FOR UPDATE`, check & composite unique constraints).
- **Cache & Async**: Redis 8 (read-through caching with explicit invalidation, atomic flash-sale quota gate, Celery broker/result backend) + Celery 5.7 (60s unpaid reservation expiry sweep, outbox delivery, CSV import jobs).

Deep dives: [Infrastructure Overview](docs/infrastructure/infra-overview.md) · [PostgreSQL 18](docs/infrastructure/postgresql.md) · [Redis 8 & Celery 5.7](docs/infrastructure/redis-and-celery.md)

---

## Quick Start

```powershell
# 1. Start PostgreSQL 18 (127.0.0.1:5434) and Redis 8 (127.0.0.1:6380)
Set-Location C:\projects\django-vue-marketplace
docker compose up -d --wait

# 2. Migrate, seed 1,000 products + 120 orders, and start Django API (Swagger: http://127.0.0.1:8000/api/docs/)
Set-Location C:\projects\django-vue-marketplace\backend
uv run python manage.py migrate
uv run python manage.py seed_demo_marketplace --products 1000 --orders 120 --reset
uv run python manage.py runserver 8000

# 3. (Optional) Celery worker + Beat for 60s overdue reservation expiry sweeps
uv run celery -A config worker -l info --pool=solo
uv run celery -A config beat -l info

# 4. Start Vue 3 frontend (http://127.0.0.1:5173/)
Set-Location C:\projects\django-vue-marketplace\frontend
npm run dev
```

### Seeded Demo Accounts (Password: `Password123!`)

| Role | Email(s) | Portal |
| :--- | :--- | :--- |
| **Platform Admin** | `admin@marketplace.local` | `/admin` |
| **Support Staff** | `staff@marketplace.local` | `/admin` (read-only) |
| **Approved Sellers (10)** | `seller1@marketplace.local` … `seller10@marketplace.local` | `/seller` |
| **Pending Applicants (2)** | `pending1@marketplace.local`, `pending2@marketplace.local` | `/seller/apply` |
| **Customer Buyers (4)** | `buyer1@marketplace.local` … `buyer4@marketplace.local` | `/`, `/orders`, `/wishlist` |

---

## Verification Suite

```powershell
# Backend: Lint + Strict Types + OpenAPI Validation + AST Boundaries & Integration Tests
Set-Location C:\projects\django-vue-marketplace\backend
uv run ruff check .
uv run mypy .
uv run python manage.py spectacular --validate --file openapi.yaml
uv run pytest

# Frontend: Architecture Check + OpenAPI TS Codegen + Type-Check + Vitest + Build
Set-Location C:\projects\django-vue-marketplace\frontend
npm run check:architecture
npm run generate:api-types
npm run type-check
npm run test:unit
npm run build
```

See [Testing & Quality Gates](docs/development/testing-and-quality-gates.md) for the full test matrix and Playwright E2E instructions.
