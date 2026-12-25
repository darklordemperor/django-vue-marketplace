# การเช็กเอาต์แบบอะตอมมิก

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/checkout.md) · Marketplace

## คำสั่งซื้อที่ล้มเหลวสามารถทำให้ตะกร้าว่างเปล่าได้หรือไม่?

มะลิกดสั่งซื้อสินค้าสองชิ้นแต่ชิ้นสุดท้ายขายหมดพอดี Unit of Work จะจัดกลุ่มการเปลี่ยนแปลงฐานข้อมูลทั้งหมดไว้ด้วยกัน เพื่อให้เมื่อเกิด exception ระบบสามารถ rollback การจองสต็อกก่อนหน้าไปพร้อมกับคำสั่งซื้อได้

```mermaid
flowchart TD
    A["ล็อกและอ่านตะกร้า"] --> B["จองสต็อก"] --> C["บันทึกคำสั่งซื้อที่แยกแล้ว"] --> D["ล้างตะกร้า"]
```

[backend/shared_kernel/infrastructure/unit_of_work.py · L16–19](../../../backend/shared_kernel/infrastructure/unit_of_work.py#L16-L19)

```python
def __enter__(self) -> DjangoUnitOfWork:
    self._atomic = transaction.atomic()
    self._atomic.__enter__()
    return self
```

อะแดปเตอร์ของ Django จะเปิดบล็อก `transaction.atomic()` ส่วน use case จะรันคำสั่งฐานข้อมูลทั้งหมดภายใต้ขอบเขตนั้น และส่งต่อ exception กลับออกผ่านอะแดปเตอร์เมื่อออกจากบล็อก

[backend/apps/orders/application/use_cases/place_order.py · L169–182](../../../backend/apps/orders/application/use_cases/place_order.py#L169-L182)

```python
created_order = self._order_repo.create_split_order(
    order_id=order_id,
    order_number=order_number,
    buyer_user_id=cmd.buyer_user_id,
    total_satang=total_satang,
    coupon_code=applied_code,
    discount_satang=total_discount,
    currency="THB",
    shipping_address=address,
    idempotency_key=cleaned_key,
    reservation_expires_at=expires_at,
    sub_orders=sub_specs,
)
self._cart_port.clear_cart(cmd.buyer_user_id)
```

การเช็กเอาต์จะบันทึกคำสั่งซื้อที่แยกตามร้านและล้างตะกร้าก็ต่อเมื่อผ่านการคำนวณราคา การจองสต็อก และการตรวจคูปองทั้งหมดแล้วเท่านั้น โดยแต่ละรายการสินค้าจะเก็บค่าแอตทริบิวต์และราคาที่เลือกไว้ ณ เวลานั้น และแต่ละรายการจัดส่งจะเก็บ[ค่าจัดส่ง](shipping.md)ไว้ด้วย

## ความล้มเหลวและการกู้คืน

การ rollback จะคงสถานะฐานข้อมูลก่อนหน้าไว้เหมือนเดิม แต่การบันทึกสมุดที่อยู่ซึ่งแยกคำขอออกมาและการเพิ่มตัวนับใน Redis อยู่นอกเหนือการรับประกันนี้ หากคำตอบสูญหายกลางทาง ควรตรวจสอบประวัติคำสั่งซื้อก่อนกดส่งซ้ำ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด จากนั้นลองไล่ดูฟิกซ์เจอร์แบบหลายผู้ขายตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [ข้อมูลร้านและค่าจัดส่ง](shipping.md) · ถัดไป · [คำขอเช็กเอาต์ซ้ำซ้อน](../concept/retries.md)
