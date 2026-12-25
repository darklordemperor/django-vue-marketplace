# ตัวกรองตัวเลือกสินค้า

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/filters.md) · Marketplace

## ทำไมสินค้าจึงผ่านตัวกรองแต่กลับไม่มีตัวเลือกที่ตรงตามเงื่อนไขเป๊ะๆ?

มะลิค้นหารองเท้าสีน้ำเงินในไซซ์ที่ต้องการ สินค้าหนึ่งชิ้นอาจมีได้หลาย SKU หน้าแคตตาล็อกจะกรองในระดับตัวสินค้า ในขณะที่ตอนสั่งซื้อผู้ซื้อจะต้องเลือก SKU เฉพาะรายการ

```mermaid
flowchart TD
    A["แอตทริบิวต์จาก URL"] --> B["ตรวจสอบการมีอยู่บน SKU"] --> C["การ์ดสินค้าที่ไม่ซ้ำกัน"]
```

[backend/apps/catalog/presentation/views.py · L159–164](../../../backend/apps/catalog/presentation/views.py#L159-L164)

```python
attr_filters: list[tuple[str, str]] = []
for param_key, param_val in request.query_params.items():
    if param_key.startswith("attr_") and param_val.strip():
        attr_key = param_key.removeprefix("attr_").strip()
        if attr_key:
            attr_filters.append((attr_key, param_val.strip()))
```

view สาธารณะจะรวบรวมพารามิเตอร์ที่ไม่ว่างซึ่งขึ้นต้นด้วย `attr_` มาเป็นคู่คีย์และค่า เช่น `attr_color=blue` จะสร้างเป็นหนึ่งเงื่อนไข

[backend/apps/catalog/infrastructure/persistence/repositories.py · L258–264](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L258-L264)

```python
if criteria.attributes:
    for attr_key, attr_value in criteria.attributes:
        qs = qs.filter(
            skus__is_active=True,
            skus__attributes__contains={attr_key: attr_value},
        )
    qs = qs.distinct()
```

แต่ละคู่เงื่อนไขจะเพิ่ม filter บนความสัมพันธ์ `skus` แยกกัน การ join ที่แยกกันอาจไปจับคู่กับตัวเลือกสินค้าคนละตัวที่เปิดขายอยู่ได้ จากนั้น `distinct()` จะตัดสินค้าที่ซ้ำออก ส่วนช่วงราคาจะเปรียบเทียบกับราคาต่ำสุดของสินค้า

## ความล้มเหลวและการกู้คืน

ควรมองกรณีที่เงื่อนไขผสมไม่ตรงกันบน SKU เดียวเป็นความเสี่ยงที่อนุมานได้จากซอร์สโค้ด ให้ตรวจสอบตัวเลือกสินค้าและราคาที่เลือกจริงในหน้ารายละเอียดสินค้า ฟิกซ์เจอร์ทดสอบที่ควรเพิ่มต่อคือกรณีที่สีน้ำเงินกับไซซ์ที่ต้องการอยู่กันคนละ SKU

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave1` ผลลัพธ์ควรผ่านทั้งหมด ลองดูโฟลเดอร์สื่อชั่วคราวและ assertion สำหรับตัวกรองหน้าร้าน

ที่เกี่ยวข้อง · [รูปภาพสินค้า](../concept/images.md)

---

ก่อนหน้า · [การค้นหาและคำแนะนำอัตโนมัติ](../concept/search.md) · ถัดไป · [การแบ่งหน้าและการโหลดด้วยเคอร์เซอร์](../concept/pagination.md)
