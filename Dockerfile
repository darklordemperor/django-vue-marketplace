# Two images from one file: `backend` (web, worker, beat, migrations) and `web` (Vue app + proxy).

FROM python:3.14-slim AS python-packages
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --group prod --no-install-project

FROM python:3.14-slim AS backend
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production
RUN useradd --system --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=python-packages /app/.venv ./.venv
COPY backend/ ./
# The key is only for this step; the running container must get its own
RUN DJANGO_SETTINGS_MODULE=config.settings.base DJANGO_SECRET_KEY=build-only \
    python manage.py collectstatic --noinput \
    && install -d -o app media
USER app
EXPOSE 8000
CMD ["gunicorn", "-c", "python:config.gunicorn_conf", "config.wsgi"]

FROM node:24-alpine AS vue-app
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM caddy:2-alpine AS web
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=vue-app /src/frontend/dist /srv/app
COPY --from=backend /app/staticfiles /srv/static
