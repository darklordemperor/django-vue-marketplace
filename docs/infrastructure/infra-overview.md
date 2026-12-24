# Infrastructure Overview

[← Docs index](../README.md)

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

```mermaid
flowchart LR
  Browser["Browser"] -->|http://127.0.0.1:5173| Vite["Vite dev server<br/>Vue 3 SPA"]
  Vite -->|proxy /api, /media| Django["Django + DRF<br/>127.0.0.1:8000"]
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
| Vite dev server | `npm run dev` | `5173` | Yes |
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
- Structured logs, request IDs, metrics, and a production Compose file are planned in Task 20 (see [TASK_LOG.md](../TASK_LOG.md)).

## Production considerations (not yet implemented)

| Area | Plan |
| :--- | :--- |
| App server | Gunicorn/Uvicorn behind a reverse proxy instead of `runserver` |
| Frontend | `npm run build` → static `dist/` served by the proxy or CDN |
| Media | Swap `LocalMediaStorageAdapter` for an object-storage adapter |
| Secrets | `DJANGO_SECRET_KEY`, DB password from a secret manager, `DJANGO_DEBUG=false` |
| Rate limiting & audit log | Task 18 |

Next: [postgresql.md](postgresql.md)
