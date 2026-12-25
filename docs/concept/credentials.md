# Account credentials

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can a correct password still fail?

A registered buyer can only open a new session when the account is active. The account manager uses Django’s password setter and the repository checks the stored hash.

```mermaid
flowchart TD
    A["Normalized email"] --> B["Hash check"] --> C["Active account"] --> D["Token pair"]
```

[backend/apps/accounts/infrastructure/persistence/repositories.py · L73–81](../../backend/apps/accounts/infrastructure/persistence/repositories.py#L73-L81)

```python
"""Verify email + password hash without leaking inactive account existence."""
record = UserModel.objects.filter(email=email).first()
if record is None:
    # Hash anyway, so response time doesn't show whether the email is registered
    UserModel().set_password(raw_password)
    return None
if not record.check_password(raw_password):
    return None
return UserMapper.to_domain(record)
```

Unknown email and password mismatch both return no account. The login use case turns that outcome into a credential error.

[backend/apps/accounts/application/use_cases/login_user.py · L27–33](../../backend/apps/accounts/application/use_cases/login_user.py#L27-L33)

```python
email = EmailAddress(cmd.email)
user = self._user_repo.authenticate(email=email.value, raw_password=cmd.password)
if user is None:
    raise InvalidCredentialsError()

user.ensure_active()
tokens = self._token_service.issue_pair(user)
```

The use case checks active state before issuing a token pair. Registration creates a customer. Store approval is a separate role change.

## Failure and recovery

The test profile uses a fast hasher. Its timings say little about real login performance. Sign-in, registration and reset requests are [limited per address](../api/api-reference.md#rate-limits). There is no account lockout or second factor.

A forgotten password is replaced through a link that works once and expires in an hour. The answer is the same whether or not the email has an account. A password change signs out every device. New accounts also get a link to confirm their email. Buying is not blocked while it is unconfirmed.

A signed-in user changes the password on the **Account** page (`/account`). It asks for the current password, so someone who finds an unlocked phone can’t take over the account. The other devices are signed out and this one stays signed in, because the answer contains new tokens. A wrong current password gives `400`, not `401`: the browser would take a `401` as an ended session.

Keep demo accounts local.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/accounts tests/wave8/test_change_password.py`. Expect the suite to pass. Compare the login rejection and authenticated API cases.

Related · [HTTP errors and recovery](../api/errors.md)

---

Previous · [HTTP errors and recovery](../api/errors.md) · Next · [Sign-in and token renewal](../concept/session.md)
