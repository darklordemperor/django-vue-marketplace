# การส่งการแจ้งเตือน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/inbox.md) · มาร์เก็ตเพลส

## คำสั่งซื้อสามารถชำระเงินสำเร็จก่อนที่ข้อความแจ้งเตือนจะปรากฏได้หรือไม่?

การชำระเงินจะบันทึก outbox event ซึ่งเป็นคำสั่งที่จัดเก็บไว้เพื่อสร้างรายการในกล่องข้อความ วิธีนี้ช่วยแยกธุรกรรมทางธุรกิจออกจากข้อความแจ้งเตือนของผู้ซื้อ

```mermaid
flowchart TD
    A["บันทึก event"] --> B["Commit ฐานข้อมูล"] --> C["งานของ Worker"] --> D["สร้างแถวในกล่องข้อความ"]
```

[backend/apps/notifications/infrastructure/tasks.py · L73–78](../../../backend/apps/notifications/infrastructure/tasks.py#L73-L78)

```python
def dispatch_after_commit(self, event_id: UUID) -> None:
    # If this step is lost, redeliver_outbox_events_task finds the saved event
    transaction.on_commit(
        lambda: enqueue_or_leave_for_sweeper(process_outbox_event_task, str(event_id)),
        robust=True,
    )
```

ตัวส่งงาน (dispatcher) จะลงทะเบียน callback ไว้กับ transaction หากเกิด rollback callback นั้นจะถูกทิ้งไป แต่หลังจาก commit สำเร็จ ระบบจะส่ง event ไปให้ Celery worker ส่วนการตั้งค่าในเครื่องและการทดสอบจะรันงานนี้ในโปรเซสเดียวกัน

[backend/apps/notifications/application/use_cases.py · L112–121](../../../backend/apps/notifications/application/use_cases.py#L112-L121)

```python
def execute(self, event_id: UUID) -> bool:
    with self._uow:
        event = self._repo.get_outbox_for_update(event_id)
        if event is None or event.status == OutboxStatus.PROCESSED:
            return False
        payload = event.payload
        recipient_raw = str(payload.get("recipient_user_id", ""))
        if not recipient_raw:
            self._repo.mark_outbox_failed(event.id)
            return False
```

ตัวประมวลผลจะล็อก event ข้ามรายการที่ประมวลผลแล้ว และทำเครื่องหมายว่าล้มเหลวหากไม่มีผู้รับ จากนั้นจึงสร้างการแจ้งเตือนและทำเครื่องหมายว่า event ประมวลผลเสร็จแล้วไปพร้อมกัน เมื่อ payload ของ event ระบุ `send_email=True` (สำหรับผลลัพธ์การชำระเงิน การจัดส่ง และข้อพิพาท) ระบบจะบันทึกแถว[อีเมลแจ้งเตือน](order-emails.md)และเข้าคิวส่งผ่าน SMTP หลัง commit ด้วย

## ความล้มเหลวและการกู้คืน

หากโปรเซสหยุดทำงานหรือ Redis ล่มทันทีหลัง commit event ที่บันทึกไว้จะยังคงอยู่ในสถานะรอส่ง รอบเก็บกวาดทุกหนึ่งนาทีจะนำไปส่งให้โดยลองซ้ำได้สูงสุดห้าครั้ง ระบบไม่มี push stream ควรเปิดดูฟีดการแจ้งเตือนใหม่และตรวจสอบสถานะคำสั่งซื้อก่อนตัดสินใจสั่งซื้อซ้ำ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองดูการทดสอบเฉพาะทางสำหรับการแบ่งหน้าด้วย cursor การ rollback และความตรงกันของ schema

ที่เกี่ยวข้อง · [อีเมลแจ้งเตือนคำสั่งซื้อ](order-emails.md) · [เอกสารอ้างอิง REST API](../api/api-reference.md)

---

ก่อนหน้า · [ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย](payouts.md) · ถัดไป · [อีเมลแจ้งเตือนคำสั่งซื้อ](order-emails.md)
