# Sign-in and token renewal

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can several requests resume after one sign-in?

Mali opens her orders after lunch. An access token identifies her requests for 30 minutes. A refresh token can obtain a replacement pair for up to seven days from issue.

```mermaid
flowchart TD
    A["401 on protected call"] --> B["Shared renewal"] --> C["Retry once"]
```

[frontend/src/core/http/http-client.ts · L101–112](../../frontend/src/core/http/http-client.ts#L101-L112)

```ts
private async tryRefreshOnce(): Promise<boolean> {
  const refreshToken = this.tokenStorage.getRefreshToken()
  if (!refreshToken) {
    return false
  }
  if (!this.refreshPromise) {
    this.refreshPromise = this.performRefresh(refreshToken).finally(() => {
      this.refreshPromise = null
    })
  }
  return this.refreshPromise
}
```

The HTTP client shares an in-flight promise within that instance and clears it on completion. Another tab has its own instance.

[backend/apps/accounts/infrastructure/security/jwt_token_service.py · L52–62](../../backend/apps/accounts/infrastructure/security/jwt_token_service.py#L52-L62)

```python
    user = self._user_repo.get_by_id(UUID(str(raw_user_id)))
    if user is None:
        raise AuthenticationDomainError("Account no longer exists.")
    user.ensure_active()
    claimed = str(incoming.get(jwt_settings.REVOKE_TOKEN_CLAIM, ""))
    if not constant_time_compare(claimed, self._password_fingerprint(user.id)):
        raise AuthenticationDomainError("Please sign in again.")
    incoming.blacklist()
    return self.issue_pair(user)
except TokenError as exc:
    raise AuthenticationDomainError("Refresh token is invalid or expired.") from exc
```

The token service checks the user, refuses tokens issued before the last password change and blacklists the incoming refresh token. Logout also revokes a refresh token. The accounts suite checks reuse after rotation and logout.

## Failure and recovery

The browser stores both tokens in localStorage, readable by same-origin scripts. Two tabs can race. Failed renewal clears storage. Sign in again and avoid sharing storage dumps. A network error alone has no automatic replay.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/accounts`. Expect the suite to pass. Compare the login rejection and authenticated API cases.

Related · [HTTP errors and recovery](../api/errors.md)

---

Previous · [Account credentials](../concept/credentials.md) · Next · [Store approval and ownership](../concept/vendor-approval.md)
