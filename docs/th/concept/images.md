# รูปภาพสินค้า

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/images.md) · Marketplace

## จะเกิดอะไรขึ้นหากการบันทึกรูปภาพสินค้าล้มเหลว?

ดาวเลือกรูปภาพหลักของสินค้า [อะแดปเตอร์จัดเก็บสื่อ](../../../backend/apps/catalog/infrastructure/adapters/media_storage.py) รองรับไฟล์ที่มีซิกเนเจอร์ PNG, JPEG หรือ WebP ขนาดไม่เกิน 5 MiB ทั้งนี้การตรวจสอบเพียงส่วนหัวไฟล์ไม่สามารถรับประกันได้ว่าทั้งไฟล์จะถอดรหัสภาพได้สมบูรณ์ ไฟล์จริงจะถูกเก็บไว้ในระบบไฟล์สื่อท้องถิ่น ส่วนแคตตาล็อกจะเก็บพาธและลำดับการแสดงผล ซึ่งแหล่งเก็บข้อมูลทั้งสองนี้มีพฤติกรรมการ rollback ต่างกัน

```mermaid
flowchart TD
    A["ตรวจสอบความเป็นเจ้าของ"] --> B["บันทึกไฟล์"] --> C["เขียนเรกคอร์ดรูปภาพ"]
```

[backend/apps/catalog/application/use_cases/manage_product_images.py · L35–43](../../../backend/apps/catalog/application/use_cases/manage_product_images.py#L35-L43)

```python
product = self._catalog_repo.get_product_by_id(cmd.product_id)
if product is None:
    raise ProductNotFoundError()
product.ensure_owned_by(store.store_id)

if len(product.images) >= MAX_IMAGES_PER_PRODUCT:
    raise ValidationDomainError(
        f"A product can have at most {MAX_IMAGES_PER_PRODUCT} gallery images."
    )
```

use case จะตรวจสอบก่อนว่าสินค้ามีอยู่จริงและเป็นของร้านค้าที่ได้รับอนุมัติแล้วก่อนจะยอมรับการอัปโหลด

[backend/apps/catalog/application/use_cases/manage_product_images.py · L55–68](../../../backend/apps/catalog/application/use_cases/manage_product_images.py#L55-L68)

```python
try:
    with self._uow:
        created = self._catalog_repo.add_product_image(
            product_id=product.id,
            file_path=stored.file_path,
            alt_text=alt_text,
            sort_order=sort_order,
            is_primary=is_primary,
            content_type=stored.content_type,
            byte_size=stored.byte_size,
        )
except Exception:
    self._media_storage.delete_file(stored.file_path)
    raise
```

เส้นทางจัดการข้อผิดพลาดจะพยายามลบไฟล์ทิ้งหากการบันทึกเมทาดาทาล้มเหลว เพราะการ rollback ฐานข้อมูลเพียงอย่างเดียวไม่สามารถยกเลิกการเขียนไฟล์บนระบบไฟล์ได้

## ความล้มเหลวและการกู้คืน

หากระบบล่มกลางคันอาจทิ้งไฟล์ตกค้าง (orphan) ไว้ หากพบรูปภาพเสีย ให้ตรวจสอบ URL ของสื่อ ไฟล์ในเครื่อง และการให้บริการไฟล์ในโหมด debug แยกจากกัน การสำรองข้อมูลเฉพาะฐานข้อมูลจะไม่ได้รวมไบต์ของไฟล์รูปภาพไปด้วย

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave1` ผลลัพธ์ควรผ่านทั้งหมด ลองดูโฟลเดอร์สื่อชั่วคราวและ assertion สำหรับตัวกรองหน้าร้าน

ที่เกี่ยวข้อง · [ตัวกรองตัวเลือกสินค้า](../concept/filters.md)

---

ก่อนหน้า · [การเลื่อนโหลดแบบไม่สิ้นสุด](../architecture/infinite-scroll.md) · ถัดไป · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md)
