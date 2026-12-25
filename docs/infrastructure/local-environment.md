# Local environment

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Why does changing the debug flag seem to have no effect?

Two developers can use the same repository and get different settings. The process chooses a settings module before the base module reads the root environment file.

```mermaid
flowchart TD
    A["Process environment"] --> B["Base settings"] --> C["Local or test overrides"]
```

[backend/config/settings/base.py · L10–15](../../backend/config/settings/base.py#L10-L15)

```python
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BASE_DIR.parent

load_dotenv(REPO_ROOT / ".env")
```

The root file supplies missing values. Existing process variables take precedence. Keep credentials out of version control and frontend build variables.

[backend/config/settings/local.py · L5–11](../../backend/config/settings/local.py#L5-L11)

```python
from config.settings.base import *  # noqa: F403
from config.settings.base import DATABASES as _BASE_DATABASES
from config.settings.base import SECRET_KEY as _ENV_SECRET_KEY
from config.settings.base import env_bool

DEBUG = True
SECRET_KEY = _ENV_SECRET_KEY or "insecure-dev-fallback-key-override-via-env-file-for-django-6"
```

The local module forces debug on after importing base and supplies a development key when none is set. Tests explicitly disable it, use an in-memory cache and run Celery tasks eagerly.

## Failure and recovery

A wrong module can expose debug information or connect to the wrong data. Verify the selected profile and database destination before any migration or demo seed.

## Prerequisites

| Tool | Version |
| :--- | :--- |
| Docker Desktop | With Compose v2 |
| Python | 3.14, managed by `uv` |
| Node.js | With `npm` (for Vite 6 / TypeScript 5.8) |

## Environment variables

Use a new database and dedicated Redis instance. Demo setup can clear cached state. Copy `.env.example` to `.env` in the repository root and adjust as needed. Set DJANGO_SETTINGS_MODULE in the process before startup to override manage.py. Values below describe local use. Use a unique DJANGO_SECRET_KEY. Never ship local settings.

| Variable | Default | Used by |
| :--- | :--- | :--- |
| `POSTGRES_DB` | `marketplace_db` | Compose, Django |
| `POSTGRES_USER` | `marketplace_user` | Compose, Django |
| POSTGRES_PASSWORD | Set a private local value before initializing the volume | Compose, Django |
| `POSTGRES_HOST` | `127.0.0.1` | Django |
| `POSTGRES_PORT` | `5434` | Compose host port, Django |
| `REDIS_URL` | `redis://127.0.0.1:6380/0` | Django cache, Celery |
| `DJANGO_SETTINGS_MODULE` | `config.settings.local` | Django, Celery |
| `DJANGO_SECRET_KEY` | Set a unique private value | Django |
| `DJANGO_DEBUG` | Base defaults to false, local forces true | Django |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Django |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | `django-cors-headers` |
| `VITE_API_BASE_URL` | `/api/v1` | Frontend HTTP client |
| `CELERY_TASK_ALWAYS_EAGER` | `true` locally: tasks run inside the web process | Django, Celery |
| `EMAIL_FILE_PATH` | Empty: emails are printed in the terminal. Set a folder to save them instead | Django |
| `FRONTEND_BASE_URL` | `http://127.0.0.1:5173` | Links in emails |
| `PAYMENT_PROVIDER` | `mock_gateway`, or `stripe` with your own test keys | Django |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | Empty. Never commit them | Django |
| `THROTTLE_*` | See `config/settings/base.py` | Rate limits |
| VITE_DEV_AUTO_LOGIN_EMAIL and VITE_DEV_AUTO_LOGIN_PASSWORD | Optional demo only, visible to client code | Development sign-in |

> [!CAUTION]
> `.env` holds local secrets and must not be committed. Only `.env.example` is tracked.

## First-time setup

**Only for an empty, disposable database and dedicated Redis.** The [demo seeder](../../backend/apps/catalog/management/commands/seed_demo_marketplace.py#L127-L139) calls flush and clears cache when a nonempty catalog falls below the requested size, even without a reset flag. Skip the seed command for any existing data.

```powershell
# 1. Infrastructure
Set-Location C:\projects\django-vue-marketplace
docker compose up -d --wait

# 2. Backend
Set-Location C:\projects\django-vue-marketplace\backend
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py seed_demo_marketplace --products 1000 --orders 120
uv run python manage.py runserver 8000

# 3. Frontend (new terminal)
Set-Location C:\projects\django-vue-marketplace\frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173/ for the app and http://127.0.0.1:8000/api/docs/ for Swagger UI.

## Demo accounts

Use the development quick switch on an isolated seeded instance. Never reuse demo credentials.

| Role | Email |
| :--- | :--- |
| Admin | `admin@marketplace.local` |
| Staff | `staff@marketplace.local` |
| Sellers | `seller1@marketplace.local` … `seller10@marketplace.local` |
| Pending applicants | `pending1@marketplace.local`, `pending2@marketplace.local` |
| Buyers | `buyer1@marketplace.local` … `buyer4@marketplace.local` |

## Daily commands

| Task | Command |
| :--- | :--- |
| Start infra | `docker compose up -d --wait` |
| Stop infra (keep data) | `docker compose down` |
| Container status | `docker compose ps` |
| Regenerate API schema | `uv run python manage.py spectacular --validate --file openapi.yaml` |
| Regenerate frontend API types | `npm run generate:api-types` |

## Troubleshooting

| Symptom | Likely cause | Fix |
| :--- | :--- | :--- |
| `connection refused` on port 5434/6380 | Docker Desktop not running or containers stopped | Start Docker Desktop, then `docker compose up -d --wait` |
| Port already in use | Another PostgreSQL/Redis on the same port | Change `POSTGRES_PORT` / the Redis port mapping in `compose.yaml` and `.env` |
| Frontend shows network errors | Django not running on 8000 | Start `runserver 8000` |
| `401` loop after a long break | Refresh token expired (7 days) | Sign in again |
| Celery worker hangs on Windows | Default prefork pool | Use `--pool=solo` |
| Frontend types out of date after an API change | `openapi.yaml` not regenerated | Run `spectacular` then `npm run generate:api-types` |

## How to check

From the root run `docker compose config -q`, then from `backend/` run `uv run python manage.py check`. Expect no configuration errors. Neither check proves live connectivity.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Health checks and diagnosis](../infrastructure/health.md) · Next · [Production with Docker](../infrastructure/production.md)
