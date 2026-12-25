# การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/expiry.md) · มาร์เก็ตเพลส

## ทำไมสต็อกถึงยังถูกจองอยู่หลังจากผ่านไปสิบห้านาที?

เส้นตายเพียงแค่ทำให้คำสั่งซื้อที่รอชำระเงินเข้าเกณฑ์ที่จะถูกเก็บกวาด Celery Beat เป็นผู้จัดตารางงาน ส่วน Celery worker เป็นผู้ลงมือทำ ทั้งสองโปรเซสมีหน้าที่แยกจากกัน

```mermaid
flowchart TD
    A["เลยกำหนดเวลา"] --> B["รอบเก็บกวาดตามตาราง"] --> C["ล็อกและตรวจซ้ำ"] --> D["ปล่อยคืนหากยังเกินกำหนด"]
```

[backend/config/settings/base.py · L235–239](../../../backend/config/settings/base.py#L235-L239)

```python
CELERY_BEAT_SCHEDULE = {
    "expire-overdue-unpaid-orders-every-60s": {
        "task": "orders.expire_overdue_orders",
        **_SWEEP_EVERY_MINUTE,
    },
```

ตารางงานจะสั่งให้กวาดล้างทุก 60 วินาที ตารางเดียวกันนี้ยังรันงานเก็บกวาดตามรอบและงานทำความสะอาดประจำคืนอื่นๆ ซึ่งมีรายการอยู่ใน [Redis และ Celery](../infrastructure/redis-and-celery.md) ค่าเริ่มต้นของงานนี้จะจัดการได้ครั้งละ 100 รายการ หากมีรายการค้างจำนวนมากอาจต้องใช้หลายรอบในการเก็บกวาด

[backend/apps/orders/application/use_cases/expire_and_analytics.py · L55–64](../../../backend/apps/orders/application/use_cases/expire_and_analytics.py#L55-L64)

```python
with self._uow_factory():
    locked_order = self._order_repo.get_for_update(order_id)
    if locked_order is None:
        continue
    # Re-verify under row lock in case payment settled concurrently
    if (
        locked_order.status != OrderStatus.PENDING_PAYMENT
        or locked_order.reservation_expires_at > now
    ):
        continue
```

แต่ละรายการที่เข้าเกณฑ์มี unit of work แยกของตัวเอง worker จะตรวจสอบสถานะและเวลาอีกครั้งภายใต้ล็อก เพื่อข้ามคำสั่งซื้อที่มีการชำระเงินสำเร็จไปแล้วในจังหวะเดียวกัน

## ความล้มเหลวและการกู้คืน

การตรวจสอบสถานะการชำระเงินไม่ได้บังคับใช้เวลาหมดอายุด้วยตัวเอง คำสั่งซื้อที่เลยกำหนดจึงอาจยังชำระเงินได้จนกว่าจะถูกกวาดล้าง ควรตรวจสอบจำนวนรายการที่เกินกำหนดและความพร้อมทำงานของ worker ก่อนเข้าไปแทรกแซงด้วยตนเอง

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase4` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองเปรียบเทียบ assertion ของแคช การหมดอายุ การวิเคราะห์ข้อมูล และขนาดข้อมูลกับส่วนที่เกี่ยวข้องข้างต้น

ที่เกี่ยวข้อง · [การวิเคราะห์ข้อมูลมาร์เก็ตเพลส](../concept/analytics.md)

---

ก่อนหน้า · [สถานะคำสั่งซื้อและการจัดส่ง](../concept/state-machines.md) · ถัดไป · [การยกเลิกและการคืนเงิน](../concept/refunds.md)
