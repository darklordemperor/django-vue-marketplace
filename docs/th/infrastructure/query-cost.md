# ต้นทุนคิวรีของแคตตาล็อก

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/query-cost.md)

## การแสดงสินค้ายี่สิบชิ้นจำเป็นต้องยิงคิวรีเพิ่มอีกยี่สิบครั้งหรือไม่?

สินค้าแต่ละชิ้นมีหมวดหมู่ รุ่นสินค้า (variants) และรูปภาพ หากดึงความสัมพันธ์แต่ละอย่างแยกทีละการ์ดจะเกิดปัญหา N+1 ซึ่งทำให้จำนวนรอบการเชื่อมต่อฐานข้อมูลคูณเพิ่มตามความยาวของรายการ

```mermaid
flowchart TD
    A["คิวรีสินค้าหลัก 1 ครั้ง"] --> B["ดึงชุดข้อมูลที่เกี่ยวข้องล่วงหน้า (Prefetch)"] --> C["เรนเดอร์หน้าเว็บ"]
```

[backend/apps/catalog/infrastructure/persistence/repositories.py · L55–57](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L55-L57)

```python
@staticmethod
def _product_queryset() -> models.QuerySet[ProductModel]:
    return ProductModel.objects.select_related("category").prefetch_related("skus", "images")
```

ORM จะ join หมวดหมู่ที่มีค่าเดียวและดึงคอลเลกชันอีกสองชุดแบบเป็นกลุ่ม วิธีนี้ช่วยจำกัดจำนวนรอบการคิวรี แต่ยังคงต้องโหลดแถวที่เกี่ยวข้องเข้ามาในหน่วยความจำ

[backend/tests/phase4/test_scale_seeder.py · L19–25](../../../backend/tests/phase4/test_scale_seeder.py#L19-L25)

```python
# Constant 6 SQL queries across 24-item catalog pages:
# count, products+category, skus prefetch, images prefetch, vendors batch, inventory batch.
with django_assert_num_queries(6):  # type: ignore[operator]
    res = client.get("/api/v1/catalog/products/?page=1&page_size=24&ordering=price_asc")

assert res.status_code == 200
body = res.json()
```

ชุดทดสอบยืนยันจำนวนคิวรีไว้ที่ 6 ครั้งสำหรับคำขอนี้ แม้ชื่อฟังก์ชันทดสอบจะยังระบุว่าห้า ให้ยึดค่าที่ตรวจสอบจริงในโค้ดเป็นงบประมาณคิวรีของสถานการณ์นี้

## ความล้มเหลวและการกู้คืน

จำนวนรุ่นสินค้าที่มากขึ้นยังคงใช้หน่วยความจำเพิ่มขึ้น ตัวกรอง การยืนยันตัวตน หรือเงื่อนไขแคชที่ต่างกันอาจทำให้จำนวนคิวรีเปลี่ยนไป ควรตรวจสอบ query plan แยกจากการนับจำนวนคำขอ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase4` ควรผ่านทั้งหมด จากนั้นเปรียบเทียบการตรวจสอบด้านแคช การหมดอายุ การวิเคราะห์ข้อมูล และสเกลกับสาขาที่เกี่ยวข้องด้านบน

ที่เกี่ยวข้อง · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)

---

ก่อนหน้า · [การตั้งค่า Timeout ของฐานข้อมูลและการตอบกลับเมื่อระบบไม่ว่าง](database-timeouts.md) · ถัดไป · [Redis และ Celery](redis-and-celery.md)
