# ที่อยู่ที่บันทึกไว้

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/addresses.md) · Marketplace

## การแก้ไขที่อยู่ที่บันทึกไว้จะเปลี่ยนข้อมูลของพัสดุที่สั่งซื้อไปแล้วหรือไม่?

มะลิเลือกที่อยู่หนึ่งรายการแล้วแก้เบอร์โทรศัพท์เฉพาะสำหรับการสั่งซื้อครั้งนี้ ระบบจะคัดลอกรายละเอียดการจัดส่งเป็นสแนปช็อตลงในคำสั่งซื้อ ดังนั้นการแก้ไขสมุดที่อยู่ภายหลังจะไม่เขียนทับคำสั่งซื้อเดิม

```mermaid
flowchart TD
    A["สมุดที่อยู่"] --> B["ฟอร์มที่แก้ไขได้"] --> C["สำเนาในคำสั่งซื้อ"]
```

[frontend/src/features/orders/presentation/pages/CheckoutPage.vue · L105–115](../../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue#L105-L115)

```ts
await addressRepository
  .createAddress({
    label: addressLabel.value.trim() || 'Home',
    recipientName: recipientName.value,
    phone: phone.value,
    addressLine: addressLine.value,
    province: province.value,
    postalCode: postalCode.value,
    isDefault: savedAddresses.value.length === 0,
  })
  .catch(() => {})
```

การบันทึกลงสมุดที่อยู่เป็นคำขอเสริมที่แยกต่างหาก ข้อผิดพลาดจากคำขอนี้จะถูกกลืนไว้ที่นี่ เพื่อให้การเช็กเอาต์ดำเนินต่อไปได้แม้ไม่ได้บันทึกที่อยู่ลงสมุด

[backend/apps/orders/application/use_cases/place_order.py · L61–67](../../../backend/apps/orders/application/use_cases/place_order.py#L61-L67)

```python
address = ShippingAddressSnapshot(
    recipient_name=cmd.recipient_name.strip(),
    phone=cmd.phone.strip(),
    address_line=cmd.address_line.strip(),
    province=cmd.province.strip(),
    postal_code=cmd.postal_code.strip(),
)
```

เซิร์ฟเวอร์จะตัดช่องว่างหัวท้ายของฟิลด์ที่ส่งมาแล้วสร้างสแนปช็อตที่อยู่จัดส่งก่อนเริ่ม transaction ทำให้คำสั่งซื้อได้รับค่าตามที่ผู้ใช้ส่งมาจริง

## ความล้มเหลวและการกู้คืน

คำสั่งซื้อที่ล้มเหลวอาจทิ้งที่อยู่ที่บันทึกใหม่ค้างไว้ในสมุดที่อยู่ได้ ให้ตรวจสอบรายละเอียดการจัดส่งจากตัวคำสั่งซื้อโดยตรง และหลีกเลี่ยงการติดข้อมูลส่วนบุคคลในภาพหน้าจอ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave2` ผลลัพธ์ควรผ่านทั้งหมด ลองไล่ดูตัวอย่างสองร้านค้าตั้งแต่ที่อยู่ คูปอง การยกเลิกบางส่วน ไปจนถึงสิทธิ์การรีวิว

ที่เกี่ยวข้อง · [การแบ่งส่วนลดคูปอง](../concept/coupons.md)

---

ก่อนหน้า · [สถานะตะกร้าที่ใช้ร่วมกัน](../architecture/cart-state.md) · ถัดไป · [การเช็กเอาต์แบบอะตอมมิก](../concept/checkout.md)
