# การคืนสินค้าและข้อพิพาท

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/disputes.md) · มาร์เก็ตเพลส

## ใครสามารถอนุมัติการคืนเงินหลังส่งสินค้าถึงมือแล้วได้?

มะลิได้รับกาน้ำร้อนที่ชำรุด ใบคำร้องขอคืนสินค้า (return ticket) จะบันทึกเหตุผลของเธอสำหรับรายการจัดส่งที่ถึงมือแล้วหนึ่งรายการ ผู้ขายสามารถตอบกลับได้ และผู้ดูแลระบบจะเป็นผู้ตัดสินใจ

```mermaid
flowchart TD
    A["พัสดุส่งถึงมือแล้ว"] --> B["ใบคำร้องของผู้ซื้อ"] --> C["การตัดสินใจของแอดมิน"] --> D["ปฏิเสธหรือคืนเงิน"]
```

[backend/apps/orders/application/use_cases/disputes.py · L135–140](../../../backend/apps/orders/application/use_cases/disputes.py#L135-L140)

```python
if target_sub.fulfillment_status != FulfillmentStatus.DELIVERED:
    raise InvalidOrderStateTransitionError(
        "Disputes can only be opened after shipment is DELIVERED."
    )
if self._dispute_repo.exists_for_sub_order(sub_order_id):
    raise ConflictDomainError("A dispute ticket already exists for this shipment.")
```

การเปิดใบคำร้องจะตรวจสอบว่าจัดส่งถึงมือแล้วและปฏิเสธใบคำร้องซ้ำ การตอบกลับต้องมาจากร้านค้าที่ได้รับอนุมัติและเป็นเจ้าของรายการนั้น ผู้ดูแลระบบสามารถตัดสินใบคำร้องที่ยังเปิดอยู่หรือที่ผู้ขายตอบกลับแล้วได้

[backend/apps/orders/application/use_cases/disputes.py · L260–272](../../../backend/apps/orders/application/use_cases/disputes.py#L260-L272)

```python
self._payment_refund_port.issue_partial_refund(
    order_id=order.id,
    sub_order_id=target_sub.id,
    buyer_user_id=order.buyer_user_id,
    amount_satang=refund_satang,
    currency=order.currency,
)
self._payout_port.record_refund_clawback(
    store_id=target_sub.store_id,
    sub_order_id=target_sub.id,
    refund_satang=refund_satang,
    order_number=order.order_number,
)
```

การอนุมัติจะคืนสต็อก ส่งคำขอคืนเงินบางส่วน และบันทึก clawback ซึ่งเป็นการหักเงินคืนจากรายได้ของผู้ขาย คำสั่งซื้อหลักจะเปลี่ยนสถานะเป็นคืนเงินแล้ว (refunded) ก็ต่อเมื่อรายการจัดส่งอื่นทั้งหมดอยู่ในสถานะสิ้นสุดแล้ว

## ความล้มเหลวและการกู้คืน

ใบคำร้องที่ถูกปฏิเสธหรือตัดสินไปแล้วไม่สามารถนำมาตัดสินซ้ำได้ ควรตรวจสอบใบคำร้อง แถวข้อมูลการชำระเงิน และบัญชีแยกประเภท (ledger) ไปพร้อมกันก่อนจะสรุปว่าความล่าช้าของกล่องข้อความคือการคืนเงินที่ล้มเหลว

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave5` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองตรวจสอบ assertion เฉพาะงานของการนำเข้าไฟล์ ค่าคอมมิชชัน ข้อพิพาท และขีดจำกัดแฟลชเซล

ที่เกี่ยวข้อง · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md)

---

ก่อนหน้า · [รีวิวจากการซื้อที่ยืนยันแล้ว](../concept/reviews.md) · ถัดไป · [ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย](../concept/payouts.md)
