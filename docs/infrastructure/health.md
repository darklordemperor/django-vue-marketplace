# Health checks and diagnosis

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## Can checkout fail while health is green?

A maintainer sees an available storefront and a failing order. The public health endpoint runs a single database query. Other dependencies need separate checks.

```mermaid
flowchart TD
    A["GET health"] --> B["Django SQL connection"] --> C["Connected response"]
```

[backend/shared_kernel/presentation/views.py · L32–36](../../backend/shared_kernel/presentation/views.py#L32-L36)

```python
def get(self, request: Request) -> Response:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1;")
        cursor.fetchone()
    return Response({"status": "ok", "database": "connected"}, status=status.HTTP_200_OK)
```

The probe executes a constant query and reads one row before returning status and database fields. It does not inspect migrations, cache contents or pending jobs.

[backend/tests/accounts/test_auth_api_integration.py · L10–15](../../backend/tests/accounts/test_auth_api_integration.py#L10-L15)

```python
@pytest.mark.django_db
def test_health_check_endpoint_reports_postgres_connected() -> None:
    client = APIClient()
    response = client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
```

The API test checks the success status and response body against a test database. It does not simulate a failed connection.

## Failure and recovery

From the root inspect `docker compose ps`. Compare /health/ on ports 5173 and 8000. If only the former fails, inspect Vite. If both succeed, check Redis with `docker compose exec redis redis-cli ping` and inspect overdue counts separately. A PONG alone cannot confirm worker activity. `GET /metrics` shows how many tasks, notifications and refunds are waiting.

## How to check

With the isolated stack running, request `GET /health/` through Vite. Expect HTTP 200 and a connected database. This only probes a SQL read.

Related · [Local infrastructure](../infrastructure/infra-overview.md)

---

Previous · [Local infrastructure](../infrastructure/infra-overview.md) · Next · [Local environment](../infrastructure/local-environment.md)
