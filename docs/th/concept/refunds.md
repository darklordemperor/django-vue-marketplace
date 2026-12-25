# การยกเลิกและการคืนเงิน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/refunds.md) · มาร์เก็ตเพลส

## มะลิสามารถยกเลิกเฉพาะรองเท้าได้ไหม?

การจัดส่งหนึ่งรายการคือส่วนของร้านค้าหนึ่งร้าน ก่อนชำระเงินจะมีเพียงสต็อกที่ต้องปล่อยคืน แต่หลังชำระเงินแล้วคำขอเดียวกันอาจต้องสร้างรายการทางการเงินใหม่

```mermaid
flowchart TD
    A["เลือกรายการจัดส่ง"] --> B["ตรวจสอบขั้นตอนปัจจุบัน"] --> C["ปล่อยคืนการจอง หรือคืนเงินรายการที่จ่ายแล้ว"]
```

[backend/apps/orders/application/use_cases/order_lifecycle.py · L432–441](../../../backend/apps/orders/application/use_cases/order_lifecycle.py#L432-L441)

```python
target_sub = order.get_sub_order(sub_order_id)
suspended = self._vendor_port.get_suspended_store_ids({target_sub.store_id})
if not target_sub.can_buyer_cancel(
    now=datetime.now(UTC), store_suspended=bool(suspended)
):
    raise InvalidOrderStateTransitionError(
        f"Cannot cancel shipment in status '{target_sub.fulfillment_status.value}'."
    )

other_subs = [s for s in order.sub_orders if s.id != sub_order_id]
```

ผู้ซื้อยกเลิกเองได้เสมอเมื่ออยู่ในสถานะรอชำระเงิน (awaiting payment) หรือกำลังดำเนินการ (processing) ส่วนรายการที่แพ็กแล้วยกเลิกได้เมื่อร้าน[ถูกระงับ](vendor-approval.md) หรือยังไม่ส่งภายใน 5 วันหลังสั่งซื้อ เส้นทางที่ยังไม่ชำระเงินจะปล่อยคืน SKU ที่เลือกและคำนวณยอดที่ต้องชำระคงเหลือใหม่

[backend/apps/orders/application/use_cases/order_lifecycle.py · L487–505](../../../backend/apps/orders/application/use_cases/order_lifecycle.py#L487-L505)

```python
self._payment_refund_port.issue_partial_refund(
    order_id=order.id,
    sub_order_id=target_sub.id,
    buyer_user_id=buyer_user_id,
    amount_satang=target_sub.paid_satang,
    currency=order.currency,
)
all_terminated = all(
    s.fulfillment_status
    in {FulfillmentStatus.CANCELLED, FulfillmentStatus.REFUNDED}
    for s in other_subs
)
next_parent_status = OrderStatus.REFUNDED if all_terminated else OrderStatus.PAID
updated = self._order_repo.update_single_sub_order_and_parent(
    order_id=order.id,
    sub_order_id=target_sub.id,
    sub_order_status=FulfillmentStatus.REFUNDED,
    parent_order_status=next_parent_status,
)
```

เส้นทางที่ชำระเงินแล้วจะคืนสต็อก ส่งคำขอคืนเงินบางส่วน และตรวจสอบว่ารายการจัดส่งอื่นทั้งหมดสิ้นสุดแล้วหรือไม่ ส่วนการคืนเงินเต็มจำนวนของทั้งคำสั่งซื้อจะเดินตามอีกเส้นทางหนึ่ง

## ความล้มเหลวและการกู้คืน

ยอดคืนเงินคือยอดที่ผู้ซื้อจ่ายให้ร้านนั้นรวมค่าจัดส่ง พัสดุที่แพ็กแล้วและยังไม่ล่าช้าจะยกเลิกแยกเฉพาะรายการไม่ได้ แต่ยังขอคืนเงินทั้งคำสั่งซื้อได้จนกว่าจะมีการจัดส่ง การชำระเงินหรือการคืนเงินทั้งคำสั่งซื้อในภายหลังจะแตะเฉพาะรายการจัดส่งที่ยังเปิดอยู่เท่านั้น ดังนั้นรายการที่ถูกยกเลิกไปแล้วจะยังคงถูกยกเลิกอยู่และสต็อกจะไม่ถูกคืนซ้ำสองครั้ง การคืนเงินเต็มจำนวนจะคืนเฉพาะยอดที่เหลืออยู่หลังจากหักยอดคืนเงินบางส่วนก่อนหน้า

เมื่อมีรายการจัดส่งใดจัดส่งออกไปแล้ว การขอคืนเงินเต็มจำนวนจะถูกปฏิเสธด้วย 409 ผู้ซื้อจะต้องเปิด[ข้อพิพาท](disputes.md)แทน หลังจากได้รับสินค้าหรือเมื่อพัสดุน่าจะสูญหาย สำหรับการชำระเงินด้วยบัตร รายการคืนเงินจะถูกบันทึกพร้อมกับการเปลี่ยนแปลงคำสั่งซื้อและส่งออกโดย [worker](payments.md)

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave2 tests/wave6/test_refunds_after_partial_cancel.py tests/wave8/test_order_problems.py` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองไล่ตามตัวอย่างแบบสองร้านค้าผ่านที่อยู่ คูปอง การยกเลิกบางส่วน และสิทธิ์การรีวิว

ที่เกี่ยวข้อง · [ที่อยู่ที่บันทึกไว้](../concept/addresses.md)

---

ก่อนหน้า · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md) · ถัดไป · [รีวิวจากการซื้อที่ยืนยันแล้ว](../concept/reviews.md)
