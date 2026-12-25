# โควตาแฟลชเซล

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/flash-sales.md) · มาร์เก็ตเพลส

## ทำไมดีลที่ยังมองเห็นอยู่ถึงล้มเหลวตอนเช็กเอาต์ได้?

ร้านค้าเปิดขายกาน้ำร้อนลดราคาสามใบ แค็ตตาล็อกจะใช้เวลาของเซิร์ฟเวอร์และจำนวนคงเหลือในการเลือกราคา นาฬิกานับถอยหลังในเบราว์เซอร์ไม่สามารถจองสิทธิ์ดีลได้

```mermaid
flowchart TD
    A["ล็อกรายการแฟลชเซลที่กำลังเปิด"] --> B["อัปเดตจำนวนขายใน SQL"] --> C["ตรวจตัวนับใน Redis"] --> D["ดำเนินการเช็กเอาต์ต่อ"]
```

[backend/apps/catalog/infrastructure/persistence/csv_and_flash_sales_repo.py · L275–284](../../../backend/apps/catalog/infrastructure/persistence/csv_and_flash_sales_repo.py#L275-L284)

```python
prev_sold = int(rec.sold_count)
if quantity > int(rec.per_user_limit):
    raise ConflictDomainError(
        f"Flash sale purchase limit is {rec.per_user_limit} units per order."
    )
if prev_sold + quantity > int(rec.quota_limit):
    raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
rec.sold_count = prev_sold + quantity
rec.save(update_fields=["sold_count", "updated_at"])
return (rec.id, int(rec.quota_limit), prev_sold)
```

ฐานข้อมูลจะตรวจสอบจำนวนที่ซื้อเทียบกับ `per_user_limit` สำหรับคำสั่งซื้อนี้และโควตาของแคมเปญ โดยบันทึกจำนวนใหม่ก่อนแล้วส่งคืนค่าก่อนหน้าเพื่อนำไปตั้งต้นให้ตัวนับ

[backend/apps/catalog/application/use_cases/csv_and_flash_sales.py · L414–425](../../../backend/apps/catalog/application/use_cases/csv_and_flash_sales.py#L414-L425)

```python
claimed = self._repo.claim_flash_quota_db(sku_id=sku_id, quantity=quantity, now=now)
if claimed is None:
    return None
flash_item_id, quota_limit, prev_sold = claimed
allowed = self._gate.try_claim_quota(
    flash_item_id=flash_item_id,
    quantity=quantity,
    quota_limit=quota_limit,
    current_db_sold=prev_sold,
)
if not allowed:
    raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
```

จากนั้น use case จะเรียก gate หากถูกปฏิเสธจะโยนข้อผิดพลาดความขัดแย้ง (conflict) และย้อนกลับ (rollback) SQL transaction ส่วน gate เองจะลบยอดที่เพิ่มเกินไปออก

## ความล้มเหลวและการกู้คืน

ความล้มเหลวที่เกิดขึ้นภายหลัง เช่น คูปองไม่ถูกต้อง อาจทำให้ SQL ย้อนกลับหลังจากที่ตัวนับใน Redis เพิ่มไปแล้ว การจองสิทธิ์ครั้งถัดไปจะตรวจพบว่า Redis นำหน้าอยู่และรีเซ็ตค่าใหม่จากจำนวนที่ล็อกไว้ในฐานข้อมูล จึงไม่มีโควตาสูญหาย

โควตาจะเคลื่อนไหวตามสต็อก เมื่อใดก็ตามที่การยกเลิก การหมดอายุ หรือการคืนเงินนำสินค้ากลับเข้าสู่สต็อกพร้อมขาย โควตานั้นก็จะถูกคืนกลับมาด้วย คำสั่งซื้อที่สร้างขึ้นก่อนเพิ่มความสามารถนี้จะไม่ได้บันทึกรายการแฟลชเซลไว้และจะไม่คืนโควตา

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave5` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองตรวจสอบ assertion เฉพาะงานของการนำเข้าไฟล์ ค่าคอมมิชชัน ข้อพิพาท และขีดจำกัดแฟลชเซล

ที่เกี่ยวข้อง · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md)

---

ก่อนหน้า · [การจัดสรรส่วนลดคูปอง](../concept/coupons.md) · ถัดไป · [การจำลองการชำระเงิน](../concept/payments.md)
