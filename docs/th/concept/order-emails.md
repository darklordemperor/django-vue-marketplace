# อีเมลแจ้งเตือนคำสั่งซื้อ

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/order-emails.md) · มาร์เก็ตเพลส

## ผู้ซื้อจะยังได้รับอีเมลหรือไม่หากเมลเซิร์ฟเวอร์ล่มชั่วคราว?

เมื่อการชำระเงินของมะลิสำเร็จ มีการอัปเดตการจัดส่ง หรือแอดมินตัดสินข้อพิพาท outbox จะสร้างรายการในกล่องข้อความและบันทึกแถวอีเมลที่คู่กันตามเงื่อนไข การแยกการส่งเมลออกจากการเช็กเอาต์ช่วยรับประกันว่าเซิร์ฟเวอร์ SMTP ที่ช้าหรือติดต่อไม่ได้จะไม่ทำให้การสั่งซื้อสะดุด

[![แผนภาพการส่งอีเมลคำสั่งซื้อที่เชื่อถือได้จาก PostgreSQL outbox ผ่านการลองซ้ำของ worker](../../concept/order-email-pipeline.jpg)](../../concept/order-email-pipeline.jpg)

```mermaid
flowchart TD
    A["ประมวลผล Outbox (send_email=true)"] --> B["บันทึก NotificationEmailModel (pending)"]
    B --> C["เข้าคิวงาน Celery หลัง commit"]
    C --> D["จองแถวข้อมูลและส่งผ่าน SMTP"]
    D -->|สำเร็จ| E["สถานะ: sent"]
    D -->|ข้อผิดพลาดชั่วคราว| F["หน่วงเวลาแบบทวีคูณ 5 ถึง 160 นาที (สูงสุด 7 ครั้ง)"]
    D -->|ถูกปฏิเสธหรือบัญชีไม่ใช้งาน| G["สถานะ: failed"]
```

[backend/apps/notifications/application/use_cases.py · L189–217](../../../backend/apps/notifications/application/use_cases.py#L189-L217)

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

use case จะจองแถวอีเมลภายใต้ล็อกระยะสั้นก่อนเรียก SMTP เพื่อไม่ให้ worker สองตัวส่งข้อความเดียวกันพร้อมกัน การปฏิเสธผู้รับแบบถาวร (`SMTPRecipientsRefused`) และบัญชีที่ไม่ได้เปิดใช้งานจะหยุดทันทีในสถานะ `failed` ส่วนความขัดข้องชั่วคราวของเครือข่ายหรือ SMTP จะตั้งเวลาลองใหม่แบบ exponential backoff (`5`, `10`, `20`, `40`, `80`, `160` นาที สูงสุด 7 ครั้ง รวมประมาณห้าชั่วโมง)

[backend/apps/notifications/infrastructure/tasks.py · L37–53](../../../backend/apps/notifications/infrastructure/tasks.py#L37-L53)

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

การเข้าคิวทำงานอยู่ภายใน `transaction.on_commit` หาก Redis ติดต่อไม่ได้ทันทีหลัง commit หรือ worker ดับกลางคัน งาน `notifications.retry_unsent_emails` จะรันทุก 60 วินาทีผ่าน Celery Beat และหยิบแถวที่ถึงกำหนดส่งมาทำครั้งละ 100 รายการ

## ความล้มเหลวและการกู้คืน

การส่งเป็นแบบ **อย่างน้อยหนึ่งครั้ง (at-least-once)**: หาก worker พังหลังจาก SMTP รับข้อความไปแล้วแต่ก่อนที่ PostgreSQL จะบันทึกว่า `sent` รอบเก็บกวาดถัดไปอาจส่งซ้ำอีกครั้ง อีเมลที่ล้มเหลวจะยังคงอยู่ใน `notification_emails` (ดูได้ใน Django admin และส่งออกผ่าน Prometheus gauge ชื่อ `marketplace_notification_emails{status="failed"}`) เพื่อให้ผู้ดูแลระบบตรวจสอบ สถานะคำสั่งซื้อและ[กระดิ่งแจ้งเตือน](notification-bell.md)ในแอปยังคงเป็นแหล่งข้อมูลหลักที่เชื่อถือได้แม้การส่งอีเมลจะล้มเหลว

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave7/test_order_emails.py` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ซึ่งครอบคลุมการส่งสำเร็จ การลองซ้ำแบบ backoff เมื่อเกิดข้อผิดพลาดชั่วคราว การจัดการกรณีถูกปฏิเสธถาวร และการป้องกันการจองส่งซ้ำ

ที่เกี่ยวข้อง · [การส่งการแจ้งเตือน](inbox.md) · [Redis และ Celery](../infrastructure/redis-and-celery.md)

---

ก่อนหน้า · [การส่งการแจ้งเตือน](inbox.md) · ถัดไป · [ข้อความที่ยังไม่ได้อ่าน](notification-bell.md)
