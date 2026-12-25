# การจำลองการชำระเงิน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/payments.md) · มาร์เก็ตเพลส

## ทำไมการชำระเงินที่ล้มเหลวถึงยังอยู่ในประวัติ?

มะลิเลือกจำลองผลลัพธ์แบบล้มเหลว แพลตฟอร์มจะบันทึกความพยายามครั้งนั้นไว้และคงสถานะคำสั่งซื้อเป็นรอชำระเงิน ในโหมดเริ่มต้นนี้จะไม่มีการติดต่อไปยังผู้ให้บริการภายนอกหรือธนาคาร สำหรับหน้าชำระเงินด้วยบัตรจริง ดูที่ [การชำระเงินด้วยบัตรผ่าน Stripe โหมดทดสอบ](#การชำระเงินด้วยบัตรผ่าน-stripe-โหมดทดสอบ)

```mermaid
flowchart TD
    A["ตรวจสอบคีย์การชำระเงิน"] --> B["อ่านคำสั่งซื้อของผู้ซื้อ"] --> C["จำลองผลลัพธ์"] --> D["บันทึกรายการธุรกรรม"]
```

[backend/apps/payments/application/use_cases/payment_operations.py · L54–61](../../../backend/apps/payments/application/use_cases/payment_operations.py#L54-L61)

```python
existing = self._payment_repo.get_by_idempotency_key(cleaned_key)
if existing is not None:
    if (
        existing.order_id != cmd.order_id
        or existing.buyer_user_id != cmd.buyer_user_id
    ):
        raise DuplicatePaymentIdempotencyMismatchError()
    return PaymentTransactionResult.from_entity(existing)
```

การค้นหาคีย์การชำระเงินจะตรวจทั้งคำสั่งซื้อและผู้ซื้อ การส่งซ้ำความพยายามที่ล้มเหลวจะได้รับผลลัพธ์ความล้มเหลวเดิมกลับไป หน้ารายละเอียดคำสั่งซื้อจะสร้างคีย์ใหม่สำหรับการกดชำระเงินแต่ละครั้ง

[backend/apps/payments/application/use_cases/payment_operations.py · L84–97](../../../backend/apps/payments/application/use_cases/payment_operations.py#L84-L97)

```python
    succeeded_tx = self._payment_repo.create_transaction(
        order_id=order_snap.order_id,
        buyer_user_id=cmd.buyer_user_id,
        amount_satang=order_snap.total_satang,
        currency=order_snap.currency,
        provider="mock_gateway",
        provider_reference=ref_code,
        idempotency_key=cleaned_key,
        status=PaymentStatus.SUCCEEDED,
        failure_reason="",
    )
    self._order_port.mark_order_paid(order_id=order_snap.order_id)

return PaymentTransactionResult.from_entity(succeeded_tx)
```

เมื่อสำเร็จ payment use case จะแจ้งฝั่ง orders ให้ทำเครื่องหมายว่าคำสั่งซื้อชำระเงินแล้ว ฝั่ง orders จะตัดยอดจองสต็อกและอัปเดตสถานะการจัดส่งภายใน database transaction เดียวกัน

## ความล้มเหลวและการกู้คืน

การลองชำระเงินครั้งใหม่ต้องทำกับคำสั่งซื้อที่ยังอยู่ในสถานะชำระเงินได้ การตอบกลับที่ขาดหายไปอาจซ่อนความสำเร็จไว้ ควรโหลดข้อมูลคำสั่งซื้อและประวัติการชำระเงินใหม่ก่อนดำเนินการอื่นต่อ

## การชำระเงินด้วยบัตรผ่าน Stripe โหมดทดสอบ

ตั้งค่า `PAYMENT_PROVIDER=stripe` พร้อม test keys ของคุณเอง แล้ว endpoint แบบจำลองจะถูกปิดการใช้งาน

```mermaid
sequenceDiagram
  participant B as ผู้ซื้อ
  participant A as Django
  participant S as Stripe
  B->>A: ชำระด้วยบัตร
  A->>S: สร้างหน้าชำระเงิน
  B->>S: ชำระเงินบนหน้า Stripe
  par ทางใดมาถึงก่อน
    S->>A: Webhook ที่มีลายเซ็นยืนยัน
  and
    B->>A: กลับมาที่เว็บและยืนยัน
  end
  A->>A: ล็อกคำสั่งซื้อ บันทึกการชำระเงินเพียงครั้งเดียว
```

- ข้อมูลบัตรไม่เคยส่งมาถึงโปรเจกต์นี้
- การคลิกชำระเงินสองครั้งจะเปิดหน้าเดิม ทั้ง webhook และการกลับมาที่เว็บสามารถมาถึงได้ทั้งคู่ แต่การชำระเงินจะถูกบันทึกเพียงครั้งเดียว
- หากเงินเข้ามาหลังจากคำสั่งซื้อถูกปิดไปแล้ว ชำระเงินไปแล้ว หรือยอดรวมเปลี่ยนไป การชำระเงินจะถูกบันทึกว่าล้มเหลวและระบบจะคืนเงินให้อัตโนมัติ
- รายการคืนเงินจะถูกบันทึกใน transaction เดียวกับการเปลี่ยนแปลงคำสั่งซื้อ จากนั้น worker จะส่งคำขอคืนเงินและลองซ้ำสูงสุด 23 ชั่วโมง หากยังไม่ได้จะถูกทำเครื่องหมายว่าล้มเหลวและแสดงใน Django admin เพื่อให้เจ้าหน้าที่จัดการ
- ชุดทดสอบใช้ [ตัวจำลองในเครื่อง](../../../backend/tests/wave6/fake_stripe.py) แทน Stripe โดยยังไม่ได้รันทดสอบกับบริการจริง

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองไล่ดู fixture แบบหลายร้านค้าตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [โควตาแฟลชเซล](../concept/flash-sales.md) · ถัดไป · [สถานะคำสั่งซื้อและการจัดส่ง](../concept/state-machines.md)
