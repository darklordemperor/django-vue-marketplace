# การจัดสรรส่วนลดคูปอง

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/coupons.md) · มาร์เก็ตเพลส

## เศษสตางค์ส่วนลดที่หารไม่ลงตัวจะไปอยู่ที่ร้านไหน?

สมมติว่าร้านค้าที่เข้าเงื่อนไขมียอดรวม 100 และ 200 สตางค์ ส่วนลดคงที่ 10 สตางค์จะถูกแบ่งเป็น 3 และ 7 สตางค์ ร้านที่สองได้รับเศษที่เหลือเพราะมีสัดส่วนทศนิยมมากกว่า

```mermaid
flowchart TD
    A["ยอดรวมย่อยที่เข้าเงื่อนไข"] --> B["คำนวณและจำกัดเพดานส่วนลด"] --> C["กระจายเศษที่เหลือ"]
```

[backend/apps/orders/domain/entities.py · L96–103](../../../backend/apps/orders/domain/entities.py#L96-L103)

```python
if coupon.discount_type == CouponDiscountType.PERCENTAGE:
    raw_discount = (eligible_total * coupon.discount_value) // 100
else:
    raw_discount = coupon.discount_value

# Preserve at least 1 satang payable per eligible sub-order
max_allowed = max(0, eligible_total - len(eligible))
total_discount = max(0, min(raw_discount, max_allowed))
```

ส่วนลดแบบเปอร์เซ็นต์ใช้การหารปัดลงเป็นจำนวนเต็ม เพดานส่วนลดรวมจะหักออกด้วยจำนวนร้านค้าที่เข้าเงื่อนไข (เพื่อให้แต่ละคำสั่งซื้อย่อยยังมียอดที่ต้องชำระอย่างน้อย 1 สตางค์) ส่วนคูปองเฉพาะร้านค้าจะใช้เฉพาะยอดของร้านนั้นในการตรวจยอดขั้นต่ำและการจัดสรรส่วนลด

[backend/apps/orders/application/use_cases/place_order.py · L137–148](../../../backend/apps/orders/application/use_cases/place_order.py#L137-L148)

```python
if raw_coupon_code:
    if self._coupon_repo is None:
        raise ValidationDomainError("Coupons are not enabled.")
    coupon = self._coupon_repo.get_for_update_by_code(raw_coupon_code)
    if coupon is None:
        raise ValidationDomainError(f"Coupon '{raw_coupon_code}' does not exist.")
    total_discount, per_store_discounts = allocate_discount_across_sub_orders(
        sub_subtotals=sub_subtotals,
        coupon=coupon,
        now=datetime.now(UTC),
    )
    self._coupon_repo.increment_used_count(coupon.id)
```

ขั้นตอนเช็กเอาต์จะจัดรูปแบบรหัสคูปอง ล็อกเรคอร์ดของคูปอง และตัดสิทธิ์การใช้งานภายใน transaction ส่วนหน้าพรีวิวเป็นเพียงการประมาณการ ฟังก์ชันจัดสรรจะเรียงลำดับเศษที่เหลือหลังจากปัดลงสัดส่วนของแต่ละร้านแล้ว

## ความล้มเหลวและการกู้คืน

การหมดอายุหรือการถูกใช้สิทธิ์โดยผู้อื่นอาจทำให้ค่าพรีวิวใช้ไม่ได้ เมื่อคำสั่งซื้อที่ยังไม่ชำระเงินถูกยกเลิกหรือหมดอายุ สิทธิ์การใช้คูปองจะถูกคืนกลับ หากยกเลิกเพียงร้านค้าเดียว สิทธิ์จะถูกคืนเมื่อไม่มีร้านค้าที่เหลือร้านใดได้รับส่วนแบ่งส่วนลดแล้ว ส่วนการคืนเงินหลังชำระเงินจะไม่คืนสิทธิ์คูปอง ควรยืนยันยอดส่วนลดสุดท้ายจากตัวคำสั่งซื้อ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave2` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองไล่ตามตัวอย่างแบบสองร้านค้าผ่านที่อยู่ คูปอง การยกเลิกบางส่วน และสิทธิ์การรีวิว

ที่เกี่ยวข้อง · [ที่อยู่ที่บันทึกไว้](../concept/addresses.md)

---

ก่อนหน้า · [คำขอจำนวนมากพร้อมกัน](../concept/concurrency.md) · ถัดไป · [โควตาแฟลชเซล](../concept/flash-sales.md)
