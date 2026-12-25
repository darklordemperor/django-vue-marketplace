# HTTP errors and recovery

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · API

## Does a network error mean the order failed?

Mali loses connectivity after clicking Place Order. The browser can distinguish a server rejection from a missing response, but cannot infer whether a write committed.

```mermaid
flowchart TD
    A["Submit form"] --> B["HTTP response or fetch failure"] --> C["Show error and reconcile"]
```

[backend/shared_kernel/presentation/exception_handler.py · L24–31](../../backend/shared_kernel/presentation/exception_handler.py#L24-L31)

```python
DOMAIN_STATUS_MAP: list[tuple[type[DomainError], int]] = [
    (ValidationDomainError, status.HTTP_400_BAD_REQUEST),
    (AuthenticationDomainError, status.HTTP_401_UNAUTHORIZED),
    (PermissionDeniedDomainError, status.HTTP_403_FORBIDDEN),
    (NotFoundDomainError, status.HTTP_404_NOT_FOUND),
    (ConflictDomainError, status.HTTP_409_CONFLICT),
    (ExternalServiceDomainError, status.HTTP_502_BAD_GATEWAY),
]
```

The server maps known business errors to HTTP statuses. Validation, missing identity, denied access, absent records and conflicts require different responses. A 502 means the payment provider did not complete the request.

[frontend/src/core/http/http-client.ts · L109–115](../../frontend/src/core/http/http-client.ts#L109-L115)

```ts
} catch {
  throw new AppError({
    code: 'network_error',
    message: 'Unable to reach the marketplace API server.',
    status: 0,
  })
}
```

A failed fetch becomes a client error with status zero. A protected 401 has a separate renewal path. The wrapper has no explicit request deadline or general backoff.

## Failure and recovery

Correct field errors for a 400, check role for a 403 and reload state after a 409. A 429 means too many attempts, so wait and try again. A `503` with `code: "busy_try_again"` and `Retry-After: 2` means PostgreSQL cancelled a lock wait or slow query (see [Database timeouts and busy responses](../infrastructure/database-timeouts.md)). For a lost response, inspect order history before retrying. A generic server failure may lack a structured envelope.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/accounts`. Expect the suite to pass. Compare the login rejection and authenticated API cases.

Related · [Account credentials](../concept/credentials.md)

---

Previous · [Schema and TypeScript drift](../api/contracts.md) · Next · [Account credentials](../concept/credentials.md)
