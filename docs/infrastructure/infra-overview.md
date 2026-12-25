# Local infrastructure

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Which process stopped when the storefront cannot load?

A browser can download Vue even if Django is offline. Vite forwards API, health and media paths to the host server. Compose runs only the two data stores.

[frontend/vite.config.ts · L20–36](../../frontend/vite.config.ts#L20-L36)

```ts
proxy: {
  '/api': {
    target: apiTarget,
    changeOrigin: true,
    // Django's development server lets only 10 connections wait, and Windows refuses the
    // rest. More requests than this wait here instead.
    agent: new Agent({ maxSockets: 8 }),
  },
  '/media': {
    target: apiTarget,
    changeOrigin: true,
  },
  '/health': {
    target: apiTarget,
    changeOrigin: true,
  },
},
```

The three proxy rules target the host loopback address. Set `DEV_API_TARGET` when port 8000 is taken. The frontend and Django run outside the database containers.

[compose.yaml · L12–19](../../compose.yaml#L12-L19)

```yaml
ports:
  - "127.0.0.1:${POSTGRES_PORT:-5434}:5432"
volumes:
  - dvm_pg18_data:/var/lib/postgresql
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER:-marketplace_user} -d $${POSTGRES_DB:-marketplace_db}"]
  interval: 5s
  timeout: 5s
```

The host port maps to the internal PostgreSQL port. The named volume persists after a normal stop. A readiness probe only checks that service.

## Failure and recovery

A healthy database cannot establish cache or worker health. Check each process and host port separately. A volume is not a tested backup. No restore drill is tracked. For a server see [Production with Docker](production.md).

## Architecture style: Modular Monolith

| Option | Fit for this project |
| :--- | :--- |
| Plain monolith | Fast to start, but modules tangle over time and boundaries are hard to see |
| **Modular monolith** (chosen) | One deployable, one database, strict module boundaries enforced by tests |
| Microservices | Real network boundaries, but needs service discovery, distributed transactions (sagas), tracing, and much more ops work |

Reasons for choosing a modular monolith:

- **Learning focus**: the goal is to understand backend and frontend concepts, not distributed-systems operations.
- **Atomic transactions**: checkout touches cart, catalog, inventory, coupons, and orders. In one database this is one `transaction.atomic()`.
- **Clear upgrade path**: modules already talk through ports, so any one can be extracted later (see [cross-module-communication.md](../architecture/cross-module-communication.md#when-to-extract-a-microservice)).

## Runtime topology (local development)

[Open the system overview](../architecture/system-overview.svg)

```mermaid
flowchart LR
  Browser["Browser"] -->|http://127.0.0.1:5173| Vite["Vite dev server<br/>Vue 3 SPA"]
  Vite -->|API, media, health| Django["Django + DRF<br/>127.0.0.1:8000"]
  Django -->|psycopg 3| PG[("PostgreSQL 18<br/>127.0.0.1:5434")]
  Django -->|cache, quota gate| Redis[("Redis 8<br/>127.0.0.1:6380")]
  Worker["Celery worker"] --> Redis
  Beat["Celery Beat"] -->|every 60s| Redis
  Worker --> PG
```

| Process | Command | Port | Required |
| :--- | :--- | :--- | :--- |
| PostgreSQL 18 (Docker `dvm-postgres18`) | `docker compose up -d --wait` | `127.0.0.1:5434 → 5432` | Yes |
| Redis 8 (Docker `dvm-redis8`) | `docker compose up -d --wait` | `127.0.0.1:6380 → 6379` | Yes |
| Django API | `uv run python manage.py runserver 8000` | `8000` | Yes |
| Vite dev server | `npm run dev -- --host 127.0.0.1` | `5173` | Yes |
| Celery worker | `uv run celery -A config worker -l info --pool=solo` | — | Optional |
| Celery Beat | `uv run celery -A config beat -l info` | — | Optional (needed for auto-expiry) |

Docker publishes both services on `127.0.0.1` only, so they are not reachable from other machines. The non-default host ports (`5434`, `6380`) avoid clashes with other local PostgreSQL/Redis installs.

## Data stores

| Store | Role | Details |
| :--- | :--- | :--- |
| PostgreSQL 18 | Source of truth for every module | [postgresql.md](postgresql.md) |
| Redis 8 | Cache, flash-sale quota counters, Celery broker and result backend | [redis-and-celery.md](redis-and-celery.md) |
| Local filesystem (`backend/media/`) | Product images (served by Django in `DEBUG`) | `LocalMediaStorageAdapter` behind `MediaStoragePort` |

## Observability today

- `GET /health/` health-check endpoint.
- Swagger UI at `/api/docs/`, raw schema at `/api/schema/`.
- Every response has an `X-Request-ID`. `GET /metrics` serves Prometheus metrics.
- In [production](production.md#logs) the logs are JSON lines with that id.

## Production

[Production with Docker](production.md) covers the server, HTTPS, logs and metrics. Not built yet:

| Area | Plan |
| :--- | :--- |
| Media | Swap `LocalMediaStorageAdapter` for an object-storage adapter |
| Secrets | A secret manager instead of the `.env.prod` file |
| Backups | Scheduled copies and a tested restore |
| Audit log | An unchangeable record of admin actions (rest of Task 18) |

## How to check

With the isolated stack running, request `GET /health/` through Vite. Expect HTTP 200 and a connected database. This only probes a SQL read.

Related · [Health checks and diagnosis](../infrastructure/health.md)

---

Previous · [Admin history](../concept/admin-history.md) · Next · [Health checks and diagnosis](../infrastructure/health.md)
