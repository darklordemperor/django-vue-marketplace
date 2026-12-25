# การนำเข้า CSV ของผู้ขาย

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/csv-import.md) · Marketplace

## สถานะเสร็จสมบูรณ์ (completed) หมายความว่าทุกแถวถูกยอมรับหรือไม่?

ดาวอัปโหลดสินค้า 30 รายการ โดยมีอยู่หนึ่งแถวที่ระบุหมวดหมู่ซึ่งไม่มีอยู่ในระบบ งานนำเข้าจะบันทึกผลลัพธ์แยกรายแถวเพื่อให้รายการที่ถูกต้องยังคงถูกนำมาใช้งานได้

```mermaid
flowchart TD
    A["อัปโหลด CSV"] --> B["ตรวจสอบและบันทึกงาน"] --> C["Worker นำเข้าทีละแถว"] --> D["สรุปผลการทำงาน"]
```

[backend/apps/catalog/presentation/views.py · L579–583](../../../backend/apps/catalog/presentation/views.py#L579-L583)

```python
result = CatalogContainer.start_seller_csv_import_use_case().execute(
    actor_user_id=UUID(str(request.user.pk)),
    filename=filename,
    csv_text=csv_text,
)
```

คำขอ HTTP ทำหน้าที่เพียงตรวจสอบไฟล์และบันทึกงานลงฐานข้อมูล จากนั้น worker จะเป็นผู้ดำเนินการนำเข้าจริง โดย Seller Studio จะแสดงความคืบหน้าให้เห็น สำหรับการตั้งค่าในเครื่อง (local settings) งานจะรันภายในคำขอทันที จึงไม่จำเป็นต้องเปิด worker

[backend/apps/catalog/application/use_cases/csv_and_flash_sales.py · L241–265](../../../backend/apps/catalog/application/use_cases/csv_and_flash_sales.py#L241-L265)

```python
def _process_next_row(
    self, job_id: UUID, rows: list[dict[str, str]], categories: dict[str, UUID]
) -> bool:
    with self._uow:
        job = self._import_repo.lock_job(job_id)
        if job is None or job.is_finished:
            return False
        index = job.processed_rows
        if index >= len(rows):
            status = "failed" if job.imported_count == 0 else "completed"
            self._import_repo.finish_job(job_id=job_id, status=status)
            return False
        error = self._import_row(rows[index], job.actor_user_id, categories)
        self._import_repo.record_row(
            job_id=job_id,
            error=None
            if error is None
            else CsvRowError(
                # The header is row 1
                row_number=index + 2,
                sku_code=_sku_code(rows[index]),
                error=error,
            ),
        )
        return True
```

สินค้าแต่ละรายการจะถูกบันทึกไปพร้อมกับความคืบหน้าของงาน หาก worker หยุดทำงานกลางคัน การรันรอบถัดไปจะทำต่อจากแถวถัดไปโดยไม่นำเข้าซ้ำ ข้อผิดพลาดรายแถวจะถูกรวบรวมเก็บไว้ ดังนั้นชุดข้อมูลที่มีทั้งแถวผ่านและไม่ผ่านจึงสามารถจบด้วยสถานะ `completed` ได้ ส่วนไฟล์ว่างและชุดข้อมูลที่มีมากกว่า 200 แถวข้อมูลจะถูกปฏิเสธตั้งแต่ขั้นตอนก่อนหน้า

## ความล้มเหลวและการกู้คืน

งานที่หยุดนิ่งไม่คืบหน้าจะถูกจัดคิวใหม่อีกครั้งโดยรอบกวาดล้างทุกหนึ่งนาที ควรตรวจสอบรายการข้อผิดพลาดและจำนวนที่นำเข้าสำเร็จก่อนส่งแถวที่แก้ไขแล้วเข้าไปใหม่ เพราะการอัปโหลดไฟล์เดิมทั้งไฟล์ซ้ำอาจชนกับรหัสสินค้าที่มีอยู่แล้ว ส่วนการส่งออกข้อมูลสินค้าและการจัดส่งเป็นการดาวน์โหลดไฟล์ CSV แยกต่างหาก

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave5` ผลลัพธ์ควรผ่านทั้งหมด ตรวจสอบ assertion เฉพาะทางสำหรับการนำเข้า ค่าคอมมิชชัน ข้อพิพาท และขีดจำกัดการขาย

ที่เกี่ยวข้อง · [โควตาแฟลชเซล](../concept/flash-sales.md)

---

ก่อนหน้า · [การแก้ไขสินค้า](product-editing.md) · ถัดไป · [การแจ้งเตือนเมื่อสินค้าในรายการโปรดกลับมาพร้อมขาย](../concept/wishlist.md)
