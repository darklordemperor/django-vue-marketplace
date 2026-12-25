# การแก้ไขสินค้า

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/product-editing.md) · มาร์เก็ตเพลส

## ถ้ามีสองคนแก้ไขสินค้าเดียวกัน หรือราคาเปลี่ยนขณะที่ผู้ซื้อกำลังเช็กเอาต์ล่ะ?

ดาวเปิดสินค้าเดียวกันบนโน้ตบุ๊กและบนโทรศัพท์ ทั้งสองหน้าแสดงราคาเดิม หากไม่มีการตรวจสอบ หน้าที่บันทึกทีหลังจะเขียนทับอีกหน้าโดยไม่มีใครรู้

สินค้าทุกชิ้นมีเลข `version` ที่เพิ่มขึ้นทุกครั้งที่แก้ไข หน้าแก้ไขจะส่งเลขเวอร์ชันที่เปิดไว้กลับมาด้วย หากสินค้ามีเวอร์ชันใหม่กว่า ระบบจะไม่บันทึกอะไรเลยและขอให้ดาวโหลดสินค้าใหม่

```mermaid
flowchart TD
    A["เปิดสินค้า เวอร์ชัน 4"] --> B["บันทึก: อัปเดตเฉพาะเมื่อ version = 4"]
    B -->|อัปเดต 1 แถว| C["บันทึกแล้ว เป็นเวอร์ชัน 5"]
    B -->|อัปเดต 0 แถว| D["409 product_changed: โหลดใหม่"]
```

[backend/apps/catalog/application/use_cases/edit_product.py · L61–81](../../../backend/apps/catalog/application/use_cases/edit_product.py#L61-L81)

```python
updated = self._catalog_repo.update_product_details(
    product_id=product.id,
    expected_version=cmd.expected_version,
    name=name,
    description=(
        product.description if cmd.description is None else cmd.description.strip()
    ),
    category_id=cmd.category_id or product.category_id,
    sku_prices=sku_prices,
)
if updated is None:
    raise ProductChangedError()

# After the save: the changed SKU rows are locked now, so no new sale can slip in
sale_prices = self._flash_repo.get_highest_sale_price_map(
    sku_ids=set(sku_prices), now=datetime.now(UTC)
)
for sku in updated.skus:
    sale_price = sale_prices.get(sku.id)
    if sale_price is not None and sku.price_satang <= sale_price:
        raise PriceBelowFlashSaleError(sku.sku_code, sale_price)
```

วิธีนี้เรียกว่า *optimistic locking* ไม่มีใครต้องรอระหว่างที่เปิดสินค้าไว้ และจะรู้ว่าชนกันตอนบันทึก use case ยังปฏิเสธราคาที่เท่ากับหรือต่ำกว่าราคาแฟลชเซลที่กำลังขายหรือวางแผนไว้ (`price_below_flash_sale`)

## คำสั่งซื้อและลิงก์เดิมจะเป็นอย่างไร?

- คำสั่งซื้อเก็บชื่อและราคาไว้เป็นของตนเอง
- ที่อยู่เว็บของสินค้ายังเหมือนเดิมหลังเปลี่ยนชื่อ
- หน้าเช็กเอาต์ส่งยอดรวมที่ผู้ซื้อเห็นมาด้วย หากราคาเปลี่ยนไประหว่างนั้น API จะตอบ `409 order_total_changed` และหน้าเว็บจะแสดงยอดใหม่ จึงไม่มีใครจ่ายในราคาที่ไม่เคยเห็น

## ความล้มเหลวและการกู้คืน

เมื่อได้รับ `product_changed` ให้โหลดใหม่แล้วแก้ไขอีกครั้ง ทุกส่วนของการแก้ไขจะถูกบันทึกพร้อมกันทั้งหมด หรือไม่บันทึกเลย

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave7/test_edit_product.py` ผลลัพธ์ควรผ่านทั้งหมด การทดสอบบนเบราว์เซอร์อยู่ที่ `frontend/e2e/edit-product.spec.ts`

ที่เกี่ยวข้อง · [คำขอจำนวนมากพร้อมกัน](concurrency.md) · [โควตาแฟลชเซล](flash-sales.md)

---

ก่อนหน้า · [รูปภาพสินค้า](images.md) · ถัดไป · [การนำเข้า CSV ของผู้ขาย](csv-import.md)
