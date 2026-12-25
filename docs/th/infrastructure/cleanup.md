# การเก็บรักษาข้อมูลและการทำความสะอาดเป็นชุดรายคืน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/cleanup.md)

## มาร์เก็ตเพลซลบโทเค็นและอีเวนต์เก่าออกโดยไม่ล็อกฐานข้อมูลได้อย่างไร?

Refresh token ที่หมดอายุ เซสชันแอดมินของ Django และ outbox events ที่ส่งแล้วจะสะสมเพิ่มขึ้นตามเวลา การลบข้อมูลนับล้านแถวด้วยคำสั่ง SQL `DELETE` ขนาดใหญ่เพียงครั้งเดียวอาจถือล็อกไว้นานและทำให้การชำระเงินสะดุด ระบบจึงใช้วิธีให้ Celery Beat รันงานรายคืนเพื่อลบแถวที่หมดอายุเป็นชุดสั้น ๆ ครั้งละ 1,000 แถวแทน

```mermaid
flowchart TD
    A["ทริกเกอร์ Beat รายคืน (20:10 / 20:20 UTC)"] --> B["เลือก primary key สูงสุด 1,000 รายการ"]
    B --> C{"ยังมีแถวเหลืออยู่หรือไม่?"}
    C -->|ใช่| D["ลบเป็นชุดในธุรกรรมสั้น ๆ"] --> B
    C -->|ไม่| E["คืนจำนวนที่ลบทั้งหมด"]
```

[backend/shared_kernel/infrastructure/cleanup.py · L6–14](../../../backend/shared_kernel/infrastructure/cleanup.py#L6-L14)

```python
def delete_in_batches(rows: models.QuerySet[models.Model], *, batch_size: int = 1_000) -> int:
    """Delete `rows` in short transactions, so nobody waits long for a lock."""
    total = 0
    while True:
        ids = list(rows.order_by("pk").values_list("pk", flat=True)[:batch_size])
        if not ids:
            return total
        rows.model._default_manager.filter(pk__in=ids).delete()
        total += len(ids)
```

แต่ละรอบจะดึง primary key สูงสุด 1,000 รายการโดยเรียงตาม `pk` แล้วลบเฉพาะ ID เหล่านั้น โดยคอมมิตทันทีในแต่ละชุดภายใต้โหมด autocommit ของ Django เพื่อให้คำขอที่เข้ามาพร้อมกันรออย่างมากเพียงแค่ชุดเล็ก ๆ หนึ่งชุด

[backend/apps/accounts/infrastructure/tasks.py · L32–42](../../../backend/apps/accounts/infrastructure/tasks.py#L32-L42)

```python
@shared_task(name="accounts.delete_expired_sign_ins")
def delete_expired_sign_ins_task() -> int:
    """Nightly: forget sign-in tokens and admin sessions that stopped working by themselves."""
    from django.contrib.sessions.models import Session
    from django.utils import timezone
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    now = timezone.now()
    return delete_in_batches(
        OutstandingToken.objects.filter(expires_at__lt=now)
    ) + delete_in_batches(Session.objects.filter(expire_date__lt=now))
```

ตารางเวลารายคืนสองรายการจะทำงานในช่วงเวลาที่การใช้งานเบาบางในประเทศไทย (20:10 UTC = 03:10 ICT และ 20:20 UTC = 03:20 ICT กำหนดไว้ใน [base.py](../../../backend/config/settings/base.py#L254-L263)):

| งาน | ตารางเวลา (UTC) | ขอบเขตที่ลบ | ข้อมูลที่เก็บไว้ |
| :--- | :--- | :--- | :--- |
| `accounts.delete_expired_sign_ins` | `20:10` ทุกวัน | แถว `OutstandingToken` และ `Session` ที่หมดอายุแล้ว | โทเค็นที่ยังใช้งานอยู่และเซสชันที่ยังไม่หมดอายุ |
| `notifications.delete_old_outbox_events` | `20:20` ทุกวัน | `OutboxEventModel` ที่มี `status="processed"` และเก่ากว่า 30 วัน | อีเวนต์สถานะ pending และ `failed` จะถูกเก็บไว้เพื่อตรวจสอบ |

## ความล้มเหลวและการกู้คืน

งานรายคืนแต่ละรายการกำหนด `expires: 3600` วินาที เพื่อไม่ให้งานที่พลาดระหว่างช่วงบำรุงรักษาสะสมค้างในคิว หากเวิร์กเกอร์หยุดทำงานกลางคัน ชุดที่คอมมิตไปแล้วจะยังคงถูกลบอยู่ และรอบถัดไปจะจัดการส่วนที่เหลือต่อ อีเวนต์ใน outbox ที่ล้มเหลวจะไม่ถูกลบอัตโนมัติ ผู้ดูแลระบบต้องตรวจสอบหรือลบออกเอง

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](local-environment.md) ให้รัน `uv run pytest tests/wave7/test_cleanup.py` ควรผ่านทั้งหมด ซึ่งยืนยันการลบเป็นชุด การรักษาเซสชัน/โทเค็นที่ยังใช้งานอยู่ และการเก็บ outbox events ที่ล้มเหลวหรือเพิ่งเกิดขึ้นไว้

ที่เกี่ยวข้อง · [Redis และ Celery](redis-and-celery.md) · [การส่งการแจ้งเตือน](../concept/inbox.md)

---

ก่อนหน้า · [Redis และ Celery](redis-and-celery.md) · ถัดไป · [การแคชหมวดหมู่และตัวกรองสินค้า](cache.md)
