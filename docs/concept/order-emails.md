# Order notification emails

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Will a buyer still get an email if the mail server is briefly down?

When Mali’s payment succeeds, a shipment updates, or an admin resolves a dispute, the outbox creates an inbox entry and optionally saves a matching email row. Separating mail delivery from checkout ensures a slow or unreachable SMTP server never blocks a purchase.

[![Reliable order email delivery from PostgreSQL outbox through worker retries](order-email-pipeline.jpg)](order-email-pipeline.jpg)

```mermaid
flowchart TD
    A["Outbox processed (send_email=true)"] --> B["Save NotificationEmailModel (pending)"]
    B --> C["Queue Celery task after commit"]
    C --> D["Claim row and send via SMTP"]
    D -->|Success| E["Status: sent"]
    D -->|Temporary error| F["Exponential backoff 5m to 160m (max 7)"]
    D -->|Refused or inactive user| G["Status: failed"]
```

[backend/apps/notifications/application/use_cases.py · L189–217](../../backend/apps/notifications/application/use_cases.py#L189-L217)

```python
def execute(self, email_id: UUID) -> bool:
    now = datetime.now(UTC)
    email = self._repo.claim_email(email_id, now=now, next_attempt_at=now + self.FIRST_WAIT)
    if email is None:
        return False
    recipient = self._recipients.get_recipient(email.notification.recipient_user_id)
    if recipient is None:
        self._repo.save_email_result(
            email_id, status=EmailStatus.FAILED, last_error="No active account"
        )
        return False
    try:
        self._mailer.send(recipient, email.notification)
    except EmailRefusedError as exc:
        self._repo.save_email_result(email_id, status=EmailStatus.FAILED, last_error=str(exc))
        return False
    except EmailUnavailableError as exc:
        logger.warning("Email %s not sent, attempt %s: %s", email_id, email.attempts, exc)
        give_up = email.attempts >= self.MAX_ATTEMPTS
        self._repo.save_email_result(
            email_id,
            status=EmailStatus.FAILED if give_up else EmailStatus.PENDING,
            # 5, 10, 20, 40, 80, 160 minutes
            next_attempt_at=now + self.FIRST_WAIT * 2 ** (email.attempts - 1),
            last_error=str(exc),
        )
        return False
    self._repo.save_email_result(email_id, status=EmailStatus.SENT)
    return True
```

The use case claims the email row under a short lock before calling SMTP so two workers do not send the same message simultaneously. Permanent recipient refusals (`SMTPRecipientsRefused`) and inactive accounts stop immediately as `failed`. Transient network or SMTP failures schedule exponential backoff (`5`, `10`, `20`, `40`, `80`, `160` minutes, up to 7 attempts — roughly five hours total).

[backend/apps/notifications/infrastructure/tasks.py · L37–53](../../backend/apps/notifications/infrastructure/tasks.py#L37-L53)

```python
@shared_task(name="notifications.retry_unsent_emails")
def retry_unsent_emails_task() -> int:
    """Periodic task sending emails whose first attempt was lost or failed."""
    from apps.notifications.container import NotificationsContainer

    return NotificationsContainer.retry_unsent_emails_use_case().execute()


class CeleryEmailQueue:
    """EmailQueuePort backed by Celery."""

    def queue_after_commit(self, email_id: UUID) -> None:
        # If this step is lost, retry_unsent_emails_task finds the saved email
        transaction.on_commit(
            lambda: enqueue_or_leave_for_sweeper(send_notification_email_task, str(email_id)),
            robust=True,
        )
```

Queueing runs inside `transaction.on_commit`. If Redis is unreachable right after commit or a worker dies mid-flight, `notifications.retry_unsent_emails` runs every 60 seconds via Celery Beat and picks up due rows in batches of 100.

## Failure and recovery

Delivery is **at-least-once**: if a worker crashes after SMTP accepts the message but before PostgreSQL records `sent`, the next sweep can send a second copy. Failed emails stay in `notification_emails` (visible in Django admin and exported via the `marketplace_notification_emails{status="failed"}` Prometheus gauge) for operator review. Order status and the in-app [notification bell](notification-bell.md) remain authoritative even when email fails.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave7/test_order_emails.py`. Expect the suite to pass, covering successful delivery, transient backoff retries, permanent refusal handling, and duplicate claim protection.

Related · [Notification delivery](inbox.md) · [Redis and Celery](../infrastructure/redis-and-celery.md)

---

Previous · [Notification delivery](inbox.md) · Next · [Unread messages](notification-bell.md)
