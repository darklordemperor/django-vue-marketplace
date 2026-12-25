# คำขอเช็กเอาต์ซ้ำซ้อน

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/retries.md) · Marketplace

## มะลิจะรู้ได้อย่างไรว่าการเช็กเอาต์ที่หมดเวลา (timeout) สำเร็จหรือไม่?

idempotency key ใช้ระบุความพยายามสั่งซื้อหนึ่งครั้งเมื่อมีการส่งคำขอซ้ำ หน้าเช็กเอาต์จะสร้างคีย์หนึ่งตัวตลอดช่วงอายุของหน้านั้น และการรีโหลดหน้าใหม่จะสร้างคีย์อีกตัว

```mermaid
flowchart TD
    A["ผู้ซื้อและคีย์เดิม"] --> B["ค้นหาคำสั่งซื้อที่บันทึกไว้"] --> C["คืนผลลัพธ์เดิม"]
```

[backend/apps/orders/application/use_cases/place_order.py · L72–81](../../../backend/apps/orders/application/use_cases/place_order.py#L72-L81)

```python
with self._uow:
    # Locked first, so a double click or second tab waits and then finds the first
    # one's order, or an empty cart
    self._cart_port.lock_cart(cmd.buyer_user_id)
    existing = self._order_repo.get_by_idempotency_key(
        buyer_user_id=cmd.buyer_user_id,
        idempotency_key=cleaned_key,
    )
    if existing is not None:
        return OrderDetailResult.from_entity(existing)
```

การค้นหาคำสั่งซื้อเดิมจะทำก่อนการอ่านตะกร้าที่อาจถูกล้างไปแล้ว การส่งคำขอซ้ำหลังจากทำรายการสำเร็จแล้วจะคืนผลลัพธ์ที่เก็บไว้ทันทีโดยไม่เปรียบเทียบทุกฟิลด์ที่ส่งมาใหม่ คีย์ที่ตัดช่องว่างแล้วต้องมีความยาว 6 ถึง 120 ตัวอักษร

[backend/apps/orders/infrastructure/persistence/models.py · L46–49](../../../backend/apps/orders/infrastructure/persistence/models.py#L46-L49)

```python
models.UniqueConstraint(
    fields=["buyer_user_id", "idempotency_key"],
    name="orders_buyer_idempotency_uniq",
),
```

ความเป็นเอกลักษณ์ถูกจำกัดขอบเขตตามผู้ซื้อใน PostgreSQL ซึ่งช่วยป้องกันไม่ให้มีการ commit แถวที่สองสำหรับคู่ `(buyer_user_id, idempotency_key)` เดียวกัน แม้คำขอสองตัวจะค้นไม่พบพร้อมกันก็ตาม

## ความล้มเหลวและการกู้คืน

[หน้าเช็กเอาต์](../../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue) จะใช้คีย์เดิมซ้ำตราบใดที่คอมโพเนนต์ยัง mount อยู่ การดับเบิลคลิกจะได้คำสั่งซื้อเดิมสองครั้ง เพราะคำขอที่สองจะ [รอล็อกตะกร้า](concurrency.md) แล้วค่อยพบคำสั่งซื้อของคำขอแรก หลังเกิด timeout ให้ตรวจสอบหน้าคำสั่งซื้อ (Orders) และอย่าใช้คีย์เก่าซ้ำกับการสั่งซื้อครั้งใหม่

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด จากนั้นลองไล่ดูฟิกซ์เจอร์แบบหลายผู้ขายตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [การเช็กเอาต์แบบอะตอมมิก](../concept/checkout.md) · ถัดไป · [การจองสต็อกและการล็อก](../concept/stock.md)
