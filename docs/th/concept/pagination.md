# การแบ่งหน้าและการโหลดด้วยเคอร์เซอร์

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/pagination.md) · Marketplace

## ทำไมปุ่มโหลดเพิ่มเติม (Load More) จึงเปลี่ยนลำดับการเรียงสินค้า?

มะลิสลับจากการแบ่งหน้าแบบมีเลขหน้ามาเป็นรายการสินค้าแบบต่อเนื่อง เคอร์เซอร์ (cursor) คือ ID ของสินค้าตัวสุดท้ายที่ส่งกลับไปแล้ว ซึ่งช่วยให้ฐานข้อมูลรู้ว่าจะดึงข้อมูลต่อจากจุดใด

```mermaid
flowchart TD
    A["ชุดข้อมูลแรก"] --> B["UUID ล่าสุดที่มองเห็น"] --> C["เฉพาะ ID ที่น้อยกว่า"]
```

[backend/apps/catalog/infrastructure/persistence/repositories.py · L272–281](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L272-L281)

```python
if has_search and criteria.ordering == "newest":
    qs = qs.order_by("-trgm_sim", "-search_rank", "-created_at", "-id")
else:
    order_field = ordering_map.get(criteria.ordering, "-created_at")
    qs = qs.order_by(order_field, "-id")

total = qs.count()
sliced = qs[offset : offset + limit]
page_rows = tuple(CatalogMapper.product_to_domain(rec) for rec in sliced)
return page_rows, total
```

เส้นทางแบบมีเลขหน้าสามารถจัดอันดับตามความเกี่ยวข้องหรือฟิลด์ที่เรียง นับจำนวนทั้งหมด และตัดแบ่งด้วย offset ได้ แต่หากมีการเพิ่มข้อมูลใหม่ ขอบเขตของแต่ละหน้าอาจขยับเลื่อนได้

[backend/apps/catalog/infrastructure/persistence/repositories.py · L311–317](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L311-L317)

```python
if cursor_id is not None:
    qs = qs.filter(id__lt=cursor_id)

rows = list(qs.order_by("-id")[: limit + 1])
has_more = len(rows) > limit
page_models = rows[:limit]
next_cursor = str(page_models[-1].id) if has_more and page_models else None
```

โหมดเคอร์เซอร์เรียงตาม UUID จากมากไปน้อย ดึงข้อมูลเกินมา 1 แถว และส่งค่าเคอร์เซอร์ถัดไปก็ต่อเมื่อยังมีข้อมูลเหลืออยู่ วิธีนี้แลกความสามารถในการกระโดดไปหน้าใดก็ได้กับคิวรีแบบช่วง (range query) ที่เรียบง่ายกว่า

## ความล้มเหลวและการกู้คืน

การเปลี่ยนตัวกรองจำเป็นต้องดึงชุดข้อมูลแรกใหม่ทั้งหมด ทั้งสองเส้นทางไม่ได้แช่แข็งราคาหรือสิทธิ์การขายข้ามคำขอ แผนการทำงานของคิวรีที่เห็นในฟิกซ์เจอร์ทดสอบอาจไม่เหมือนกับระบบจริงที่มีขนาดใหญ่กว่า

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3` ผลลัพธ์ควรผ่านทั้งหมด ตรวจสอบการทดสอบที่แยกกันสำหรับการโหลดต่อด้วยเคอร์เซอร์ การ rollback และความสอดคล้องของสกีมา

ที่เกี่ยวข้อง · [คู่มืออ้างอิง REST API](../api/api-reference.md)

---

ก่อนหน้า · [ตัวกรองตัวเลือกสินค้า](../concept/filters.md) · ถัดไป · [การเลื่อนโหลดแบบไม่สิ้นสุด](../architecture/infinite-scroll.md)
