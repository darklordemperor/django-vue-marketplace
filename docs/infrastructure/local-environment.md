# Local Environment

[← Docs index](../README.md)

## Prerequisites

| Tool | Version |
| :--- | :--- |
| Docker Desktop | With Compose v2 |
| Python | 3.14, managed by `uv` |
| Node.js | With `npm` (for Vite 6 / TypeScript 5.8) |

## Environment variables

Copy `.env.example` to `.env` in the repository root and adjust as needed.

| Variable | Default | Used by |
| :--- | :--- | :--- |
| `POSTGRES_DB` | `marketplace_db` | Compose, Django |
| `POSTGRES_USER` | `marketplace_user` | Compose, Django |
| `POSTGRES_PASSWORD` | `change_me_local_dev_only` | Compose, Django |
| `POSTGRES_HOST` | `127.0.0.1` | Django |
| `POSTGRES_PORT` | `5434` | Compose host port, Django |
| `REDIS_URL` | `redis://127.0.0.1:6380/0` | Django cache, Celery |
| `DJANGO_SETTINGS_MODULE` | `config.settings.local` | Django, Celery |
| `DJANGO_SECRET_KEY` | placeholder | Django |
| `DJANGO_DEBUG` | `true` | Django |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Django |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | `django-cors-headers` |
| `VITE_API_BASE_URL` | `/api/v1` | Frontend HTTP client |
| `VITE_DEV_AUTO_LOGIN_EMAIL` / `_PASSWORD` | `buyer1@marketplace.local` / `Password123!` | Dev auto-login shortcut |

> [!CAUTION]
> `.env` holds local secrets and must not be committed. Only `.env.example` is tracked.

## First-time setup

```powershell
# 1. Infrastructure
Set-Location C:\projects\django-vue-marketplace
docker compose up -d --wait

# 2. Backend
Set-Location C:\projects\django-vue-marketplace\backend
uv sync
uv run python manage.py migrate
uv run python manage.py seed_demo_marketplace --products 1000 --orders 120 --reset
uv run python manage.py runserver 8000

# 3. Frontend (new terminal)
Set-Location C:\projects\django-vue-marketplace\frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173/ for the app and http://127.0.0.1:8000/api/docs/ for Swagger UI.

## Demo accounts

All seeded accounts use the password `Password123!`.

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
| Reset infra data | `docker compose down -v` (deletes volumes) |
| Container status | `docker compose ps` |
| Reseed demo data | `uv run python manage.py seed_demo_marketplace --products 1000 --orders 120 --reset` |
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
