# ข้อมูลร้านและค่าจัดส่ง

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/shipping.md) · มาร์เก็ตเพลส

## มะลิต้องจ่ายค่าจัดส่งเท่าไรเมื่อซื้อจากสองร้าน?

แต่ละร้านส่งพัสดุของตนเอง จึงคิดค่าจัดส่งแยกกัน ดาวคิดค่าจัดส่ง ฿50 และส่งฟรีเมื่อซื้อครบ ฿1,000 ส่วนร้านรองเท้าส่งฟรี

| | กาน้ำร้อน ฿600 | รองเท้า ฿400 | รวม |
| --- | ---: | ---: | ---: |
| สินค้า | 60,000 | 40,000 | 100,000 |
| ค่าจัดส่ง | 5,000 | 0 | 5,000 |
| มะลิจ่าย (สตางค์) | 65,000 | 40,000 | 105,000 |

[backend/apps/vendors/domain/value_objects.py · L25–29](../../../backend/apps/vendors/domain/value_objects.py#L25-L29)

```python
def fee_for(self, goods_satang: int) -> int:
    """The fee for goods worth this much before any coupon."""
    if self.free_from_satang is not None and goods_satang >= self.free_from_satang:
        return 0
    return self.fee_satang
```

ยอดที่ใช้คำนวณคือราคาสินค้าก่อนหักคูปอง ค่าจัดส่งในตะกร้าจึงไม่เปลี่ยนเมื่อมะลิใส่คูปองตอนเช็กเอาต์

## ดาวแก้ไขได้ที่ไหน?

ที่ส่วน **ข้อมูลร้าน** ในหน้าผู้ขาย พร้อมกับชื่อและคำอธิบายร้าน คำสั่งซื้อที่สั่งไปแล้วยังใช้ชื่อและค่าจัดส่งเดิม ที่อยู่เว็บของร้านไม่เปลี่ยน ลิงก์ที่แชร์ไปแล้วจึงยังใช้ได้

ร้านใหม่เริ่มต้นด้วยการส่งฟรี และค่าจัดส่งสูงสุดคือ ฿10,000

## ตะกร้ากับหน้าเช็กเอาต์ตรงกันได้อย่างไร?

ทั้งสองส่วนเรียกคิวรีเดียวกันในโมดูล vendors:

[backend/apps/vendors/application/use_cases/queries.py · L78–83](../../../backend/apps/vendors/application/use_cases/queries.py#L78-L83)

```python
stores = self._vendor_repo.get_by_ids(set(goods_satang_by_store))
return {
    store_id: stores[store_id].shipping.fee_for(goods_satang)
    for store_id, goods_satang in goods_satang_by_store.items()
    if store_id in stores
}
```

หากดาวขึ้นค่าจัดส่งขณะที่มะลิอยู่หน้าเช็กเอาต์ ยอดรวมจะไม่ตรงกับที่มะลิเห็น API จะตอบ `409 order_total_changed` และหน้าเว็บจะแสดงยอดใหม่

## ใครได้รับค่าจัดส่ง?

ร้านได้รับเต็มจำนวน ค่าคอมมิชชัน 5% คิดจากราคาสินค้าเท่านั้น [การคืนเงิน](refunds.md)ของรายการจัดส่งจะรวมค่าจัดส่ง และ [clawback](payouts.md) จะหักค่าจัดส่งคืนด้วย

## ความล้มเหลวและการกู้คืน

หากค่าจัดส่งในคำสั่งซื้อดูไม่ถูกต้อง ให้เทียบกับ `seller_sub_orders.shipping_fee_satang` ไม่ใช่กับการตั้งค่าปัจจุบันของร้าน เพราะค่าจัดส่งถูกคัดลอกไว้ตอนสั่งซื้อ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave8/test_shop_details.py tests/wave8/test_shipping_fees.py` ผลลัพธ์ควรผ่านทั้งหมด การทดสอบบนเบราว์เซอร์อยู่ที่ `frontend/e2e/delivery.spec.ts`

ที่เกี่ยวข้อง · [การจัดสรรคูปองส่วนลด](coupons.md) · [ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย](payouts.md)

---

ก่อนหน้า · [ที่อยู่ที่บันทึกไว้](addresses.md) · ถัดไป · [การเช็กเอาต์แบบอะตอมมิก](checkout.md)
