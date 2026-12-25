# Production with Docker

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## What runs on the server?

One [Dockerfile](../../Dockerfile) builds two images. [compose.prod.yaml](../../compose.prod.yaml) starts them with PostgreSQL and Redis on one machine.

```mermaid
flowchart LR
  Buyer["Browser"] -->|HTTPS| Web["web: Caddy<br/>Vue app, static files, images"]
  Web -->|/api, /admin, /health| Backend["backend: gunicorn"]
  Backend --> PG[("postgres")]
  Backend --> Redis[("redis")]
  Web -->|open notification streams| Live["live: async gunicorn"]
  Redis --> Live
  Beat["beat: sweeps & nightly cleanup"] --> Redis
  Redis --> Worker["worker: emails, refunds,<br/>imports, notifications, expiry"]
  Worker --> PG
  Backup["backup: daily dump<br/>+ scratch restore"] --> PG
```

| Service | Note |
| :--- | :--- |
| `web` | The only service with open ports. [Caddy](../../deploy/Caddyfile) gets and renews the HTTPS certificate |
| `migrate` | Updates the database (`DB_STATEMENT_TIMEOUT_MS=0`), then exits. The others wait for it |
| `backend` | Runs as a normal user on a read-only file system |
| `live` | Keeps one connection open per visitor for [live notifications](../concept/notification-bell.md). Without it the bell updates every 30 seconds |
| `worker` | **Required.** Without it no email, refund, CSV import or notification goes out |
| `beat` | **Required, and only one.** Starts the every-minute sweeps and nightly cleanup |
| `backup` | Runs [deploy/backup.sh](../../deploy/backup.sh) daily, verifying each dump in a scratch database |

## Start it

The domain must point to the server, with ports 80 and 443 open.

```powershell
Copy-Item .env.prod.example .env.prod   # then fill it in
docker compose --env-file .env.prod -f compose.prod.yaml up -d --build --wait
docker compose --env-file .env.prod -f compose.prod.yaml exec backend python manage.py createsuperuser
```

Run the second command again to deploy a new version. The end of `.env.prod.example` has the values for trying this on your own computer without a domain.

Django refuses to start when a required value is missing, still has its public example value, or when simulated payments are on without `ALLOW_SIMULATED_PAYMENTS=true`. Only Stripe **test** keys are accepted, so this setup can't take real money yet.

## Logs

Each line from `backend`, `worker` and `beat` is one JSON object. A request gets an id, returned as `X-Request-ID`. The tasks it starts carry the same id, so one search shows the whole story:

```powershell
docker compose --env-file .env.prod -f compose.prod.yaml logs --no-log-prefix backend worker | Select-String "<request id>"
```

The request line has the method, path, status, time and user id. The query string is left out because it can hold personal data. The code is in [observability.py](../../backend/shared_kernel/infrastructure/observability.py) and the [middleware](../../backend/shared_kernel/presentation/observability.py).

## Metrics

`http://backend:8000/metrics` is in Prometheus format. Caddy doesn't publish it, so run the collector in the same Docker network. No collector or dashboard is included.

| Metric | Watch for |
| :--- | :--- |
| `marketplace_http_requests_total` | A growing share of `status="5xx"` codes |
| `marketplace_http_request_duration_seconds` | Slow routes |
| `marketplace_task_queue_length` | A number that keeps growing: the worker is down or too slow |
| `marketplace_outbox_events{status="pending"}` | The same, for notifications |
| `marketplace_notification_emails{status="failed"}` | Emails that could not be delivered after retries or recipient refusal |
| `marketplace_gateway_refunds{status="failed"}` | Anything above 0: a person must send that refund. Django admin lists them |

## Failure and recovery

The `backup` service saves a verified daily database dump and copies uploaded images from the `media` volume into `BACKUP_DIR` (default `./backups`, kept for `BACKUP_KEEP_DAYS=14`). Copy that folder to another machine as well so a local disk failure cannot take both the live volume and the backups. See [Automated backups and verified restore](backups.md) for the exact backup and atomic restore commands.

`down` keeps all data. `down -v` deletes it.

## How to check

The `production` job in [ci.yml](../../.github/workflows/ci.yml) builds and starts everything with throwaway values, requests the site, API, and admin styles, checks that metrics stay private, and runs a full `backup.sh now` and `backup.sh restore` drill. To measure local throughput against a trial copy on `http://localhost:8088`, see [Concurrent load and speed testing](../development/load-testing.md).

Related · [Automated backups and verified restore](backups.md) · [Redis and Celery](redis-and-celery.md)

---

Previous · [Local environment](local-environment.md) · Next · [Automated backups and verified restore](backups.md)
