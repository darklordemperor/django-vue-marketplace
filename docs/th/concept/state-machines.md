# สถานะคำสั่งซื้อและการจัดส่ง

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/state-machines.md) · มาร์เก็ตเพลส

## ทำไมคำสั่งซื้อถึงชำระเงินแล้วในขณะที่รองเท้ายังอยู่ระหว่างขนส่ง?

การชำระเงินและการจัดส่งมีสถานะแยกจากกัน state machine จะระบุว่าการเปลี่ยนสถานะขั้นถัดไปแบบใดที่ทำได้ ร้านหนึ่งอาจจัดส่งถึงมือแล้วในขณะที่อีกร้านกำลังแพ็กสินค้าอยู่

[backend/apps/orders/domain/entities.py · L235–247](../../../backend/apps/orders/domain/entities.py#L235-L247)

```python
"""Validate and apply seller fulfillment transition."""
expected_next = _ALLOWED_SELLER_TRANSITIONS.get(self.fulfillment_status)
if expected_next != target_status:
    raise InvalidOrderStateTransitionError(
        f"Cannot transition sub-order from '{self.fulfillment_status.value}' "
        f"to '{target_status.value}'."
    )

cleaned_tracking = tracking_number.strip()
if target_status == FulfillmentStatus.SHIPPED and len(cleaned_tracking) < 3:
    raise InvalidOrderStateTransitionError(
        "A shipping tracking number (at least 3 characters) is required when shipping."
    )
```

ชั้น domain จะเปรียบเทียบขั้นตอนที่ร้องขอกับสถานะถัดไปที่อนุญาต การเปลี่ยนเป็นสถานะจัดส่งแล้วต้องระบุเลขพัสดุหลังตัดช่องว่างแล้วอย่างน้อย 3 ตัวอักษร

[backend/apps/orders/application/use_cases/order_lifecycle.py · L253–255](../../../backend/apps/orders/application/use_cases/order_lifecycle.py#L253-L255)

```python
saved = self._order_repo.save_sub_order_fulfillment(transitioned)
if saved.fulfillment_status == FulfillmentStatus.DELIVERED:
    _credit_seller(self._payout_port, saved, release_at=now + RETURN_WINDOW)
```

เมื่อจัดส่งสำเร็จ ระบบจะบันทึกยอดขายผ่าน payout port และผู้ขายจะถอนเงินได้เมื่อ[หมดเวลาคืนสินค้า](payouts.md) คำสั่งซื้อหลักยังคงสถานะชำระเงินแล้วในขณะที่การจัดส่งของแต่ละร้านดำเนินต่อไปอย่างอิสระ

## ความล้มเหลวและการกู้คืน

ควรโหลดข้อมูลใหม่ก่อนลองเปลี่ยนสถานะที่อาจล้าสมัย การคลิกซ้ำครั้งที่สองอาจผิดเงื่อนไขหลังจากครั้งแรกสำเร็จไปแล้ว สินค้าที่ถึงมือแล้วหรือสูญหายต้องเข้าสู่[ขั้นตอนข้อพิพาท](disputes.md)เพื่อขอคืนเงิน

## เอกสารอ้างอิง

การเปลี่ยนสถานะถูกบังคับใช้ใน **ชั้น domain** (pure Python) การเปลี่ยนสถานะที่ไม่ถูกต้องจะโยน domain error ซึ่งตัวจัดการข้อยกเว้นส่วนกลางจะแปลงเป็น HTTP `409` หรือ `400`

## คำสั่งซื้อหลัก (`orders.status`)

Enum: `OrderStatusEnum` = `pending_payment | paid | cancelled | refunded`.

```mermaid
stateDiagram-v2
  [*] --> pending_payment: เช็กเอาต์
  pending_payment --> paid: ชำระเงินสำเร็จ
  pending_payment --> cancelled: ผู้ซื้อยกเลิก / การจองหมดอายุ
  paid --> refunded: คืนเงินเต็มจำนวน หรือคำสั่งซื้อย่อยทั้งหมดถูกคืนเงิน/ยกเลิก
```

## คำสั่งซื้อย่อยของร้านค้า (`seller_sub_orders.fulfillment_status`)

Enum: `FulfillmentStatusEnum` = `awaiting_payment | processing | packed | shipped | delivered | cancelled | refunded`.

```mermaid
stateDiagram-v2
  [*] --> awaiting_payment: เช็กเอาต์
  awaiting_payment --> processing: คำสั่งซื้อชำระเงินแล้ว
  awaiting_payment --> cancelled: ผู้ซื้อยกเลิกรายการของร้าน (คืนสต็อก)
  processing --> refunded: คืนเงินบางส่วน + คืนสต็อก
  processing --> packed: ผู้ขายแพ็กสินค้า
  packed --> refunded: ผู้ซื้อยกเลิก (ช้าเกิน 5 วันหรือร้านถูกระงับ)
  packed --> shipped: ผู้ขายใส่เลขพัสดุ
  shipped --> delivered: ผู้ขายยืนยันส่งถึง หรือผู้ซื้อยืนยันว่าได้รับ
  shipped --> refunded: แอดมินอนุมัติคำร้องพัสดุสูญหาย
  delivered --> refunded: แอดมินอนุมัติข้อพิพาท RMA
```

ผลข้างเคียง (Side effects):

| การเปลี่ยนสถานะ | ผลข้างเคียง |
| :--- | :--- |
| `awaiting_payment → processing` | ฝั่ง inventory ตัดยอดการจองสต็อก และสร้างการแจ้งเตือน outbox `order.paid` |
| `processing` หรือ `packed → refunded` (ผู้ซื้อยกเลิกบางส่วน) | คืนสต็อก และทำรายการคืนเงินบางส่วนแบบ idempotent ใน `payments` |
| `awaiting_payment → cancelled` (ผู้ซื้อยกเลิกหรือหมดอายุ) | คืนสต็อก โควตาแฟลชเซล และคืนสิทธิ์คูปองเมื่อไม่มีร้านที่ใช้ส่วนลดเหลืออยู่ |
| `* → delivered` | ฝั่ง `payouts` บันทึก `sale_credit` และ `platform_fee` (5% ของราคาสินค้า) และพักเงินไว้ 7 วันหรือจนกว่าผู้ซื้อยืนยันว่าได้รับ |
| `shipped → refunded` (พัสดุสูญหาย) | คืนเงินบางส่วนและส่ง outbox `dispute.resolved` โดยไม่คืนสต็อกและไม่มี clawback |
| `delivered → refunded` (RMA) | คืนสต็อก คืนเงินบางส่วน บันทึกบัญชี `refund_clawback` และส่ง outbox `dispute.resolved` |
| ทุกการเปลี่ยนสถานะโดยผู้ขาย | ส่งการแจ้งเตือน outbox `sub_order.fulfillment_updated` ให้ผู้ซื้อ |

## การจองสต็อก (`stock_reservations`)

```mermaid
stateDiagram-v2
  [*] --> active: เช็กเอาต์ล็อก stock_items (เรียงตามลำดับ)
  active --> committed: ชำระเงินสำเร็จ
  active --> released: ยกเลิกหรือหมดอายุ
```

อายุการจองสต็อก (TTL) คือ 15 นาที (`RESERVATION_TTL_MINUTES` ใน `place_order.py`) โดย Celery Beat จะตั้งเวลาเรียก `orders.expire_overdue_orders` ทุก 60 วินาที

## ธุรกรรมการชำระเงิน (`payment_transactions.status`)

Enum: `PaymentStatusEnum` = `succeeded | failed | refunded`. เมื่อใช้ Stripe ผู้ซื้อจะชำระเงินบน[หน้าชำระเงินของ Stripe](payments.md) ส่วนผู้ให้บริการแบบจำลองเปิดให้ผู้ซื้อเลือกจำลอง `succeed` หรือ `fail` ได้ สำหรับผู้ซื้อรายเดียวกัน การลองซ้ำรายการที่เสร็จสิ้นแล้วด้วย `idempotency_key` เดิมจะได้รับธุรกรรมเดิมกลับไป

## ข้อพิพาท RMA (`dispute_tickets.status`)

```mermaid
stateDiagram-v2
  [*] --> open: ผู้ซื้อเปิดเรื่อง (ถึงมือแล้ว หรืออยู่ระหว่างขนส่งครบ 14 วัน)
  open --> seller_responded: ผู้ขายตอบกลับ
  open --> approved_refund: แอดมินอนุมัติ
  open --> rejected: แอดมินปฏิเสธ
  seller_responded --> approved_refund: แอดมินอนุมัติ
  seller_responded --> rejected: แอดมินปฏิเสธ
```

คำสั่งซื้อย่อยหนึ่งรายการมีข้อพิพาทที่ยังเปิดอยู่ได้ครั้งละหนึ่งรายการ (บังคับด้วยข้อจำกัดในฐานข้อมูล) และเปิดครั้งที่สองได้เฉพาะเมื่อพัสดุที่เคยแจ้งว่าสูญหาย[มาถึงในภายหลัง](disputes.md)

## คำขอถอนเงิน (`payout_requests.status`)

```mermaid
stateDiagram-v2
  [*] --> pending: ผู้ขายส่งคำขอ (ตรวจยอดคงเหลือภายใต้ล็อก)
  pending --> paid: แอดมินอนุมัติ และบันทึก payout_settlement
  pending --> rejected: แอดมินปฏิเสธ
```

ประเภทของรายการบัญชี (Ledger entry): `sale_credit` (+), `platform_fee` (−), `payout_settlement` (−), `refund_clawback` (−) ยอดเงินที่ถอนได้คือผลรวมของรายการบัญชีทั้งหมดหักด้วยยอดที่พักไว้และคำขอถอนเงินที่รออนุมัติ

## ร้านค้าของผู้ขาย (`vendor_stores.status`)

Enum: `VendorStatusEnum` = `pending | approved | suspended`. เฉพาะร้านค้าสถานะ `approved` เท่านั้นที่ขายได้ ขั้นตอนเช็กเอาต์จะข้าม SKU จากร้านที่ยังไม่ได้รับอนุมัติ ส่วนร้านที่ถูกระงับ (`suspended`) ยัง[จัดการคำสั่งซื้อเดิมให้เสร็จ](vendor-approval.md)ได้

## สินค้า (`products.status`)

Enum: `ProductStatusEnum` = `draft | active | archived`. เฉพาะสินค้าสถานะ `active` เท่านั้นที่แสดงบนหน้าร้าน

## รายการแฟลชเซล

รายการแฟลชเซลจะมีผลเมื่อ `starts_at ≤ now < ends_at` และ `sold_count < quota_limit` ขณะที่เปิดใช้งาน ราคา `sale_price_satang` จะใช้แทนราคา SKU ในตะกร้าและตอนเช็กเอาต์ เมื่อโควตาหมด เช็กเอาต์จะตอบกลับ `409 Conflict` ดูเพิ่มเติมที่ [redis-and-celery.md](../infrastructure/redis-and-celery.md)

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองไล่ดู fixture แบบหลายร้านค้าตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [การจำลองการชำระเงิน](../concept/payments.md) · ถัดไป · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)
