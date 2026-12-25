# Database timeouts and busy responses

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Infrastructure

## What happens when one slow query or locked row holds up other shoppers?

Without database time limits, a single stuck transaction or heavy query can pile up Gunicorn workers until the whole marketplace stops responding. PostgreSQL session options bound how long any web request may wait for a lock, run a query, or sit idle in a transaction.

```mermaid
flowchart TD
    A["API request enters PostgreSQL"] --> B{"Completes within limits?"}
    B -->|Yes| C["Normal HTTP response"]
    B -->|Lock timeout 5s / Statement 30s / Deadlock| D["OperationalError (BUSY_ERRORS)"]
    D --> E["HTTP 503 busy_try_again + Retry-After: 2"]
```

[backend/config/settings/base.py · L103–113](../../backend/config/settings/base.py#L103-L113)

```python
# One stuck request must not make everyone else wait forever. 0 switches a limit off.
"OPTIONS": {
    "options": " ".join(
        f"-c {name}={os.getenv(variable, default)}"
        for name, variable, default in (
            ("lock_timeout", "DB_LOCK_TIMEOUT_MS", "5000"),
            ("statement_timeout", "DB_STATEMENT_TIMEOUT_MS", "30000"),
            ("idle_in_transaction_session_timeout", "DB_IDLE_TIMEOUT_MS", "60000"),
        )
    )
},
```

Every connection opened by Django sets three PostgreSQL limits: 5 seconds waiting for a lock, 30 seconds for a single statement, and 60 seconds idle inside an open transaction. Setting a variable to `0` disables that limit; the `migrate` service in [compose.prod.yaml](../../compose.prod.yaml#L64-L67) sets `DB_STATEMENT_TIMEOUT_MS: "0"` so large schema changes are never cut off mid-flight.

[backend/shared_kernel/presentation/exception_handler.py · L34–35](../../backend/shared_kernel/presentation/exception_handler.py#L34-L35)

```python
# Someone else held a row too long, or a query passed the time limit. Trying again can work.
BUSY_ERRORS = (pg_errors.LockNotAvailable, pg_errors.DeadlockDetected, pg_errors.QueryCanceled)
```

[backend/shared_kernel/presentation/exception_handler.py · L57–69](../../backend/shared_kernel/presentation/exception_handler.py#L57-L69)

```python
if isinstance(exc, OperationalError) and isinstance(exc.__cause__, BUSY_ERRORS):
    logger.warning("Database busy: %s", type(exc.__cause__).__name__)
    return Response(
        {
            "error": {
                "code": "busy_try_again",
                "message": "The shop is very busy right now. Please try again.",
                "details": {},
            }
        },
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
        headers={"Retry-After": "2"},
    )
```

When PostgreSQL cancels a statement or lock wait, the shared DRF exception handler converts `LockNotAvailable`, `DeadlockDetected`, and `QueryCanceled` into a structured `503 Service Unavailable` with `code: "busy_try_again"` and a `Retry-After: 2` header instead of an unstructured 500 error.

## Failure and recovery

A `503 busy_try_again` rolls back the database transaction cleanly, so no partial write commits. Clients can retry safely when using an [idempotency key](../concept/retries.md). If `Database busy` warnings spike in logs, inspect long-running queries and lock contention before raising the timeout values.

## How to check

From `backend/` with [isolated test services](local-environment.md), run `uv run pytest tests/wave7/test_database_limits.py`. Expect the suite to pass, confirming that the PostgreSQL session timeouts are active and that lock/statement cancellations return `503` with `busy_try_again` and `Retry-After: 2`.

Related · [PostgreSQL schema](postgresql.md) · [HTTP errors and recovery](../api/errors.md)

---

Previous · [PostgreSQL schema](postgresql.md) · Next · [Catalog query cost](query-cost.md)
