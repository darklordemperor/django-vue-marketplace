# การจองสต็อกและการล็อก

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/stock.md) · มาร์เก็ตเพลส

## จะเกิดอะไรขึ้นหากผู้ซื้อสองคนต้องการกาน้ำร้อนใบสุดท้าย?

การจองสต็อก (reservation) จะย้ายจำนวนสินค้าออกจากสต็อกพร้อมขายจนกว่าจะมีการชำระเงินหรือปล่อยคืน ส่วนการล็อกแถวข้อมูล (row lock) จะทำให้คำขอเขียนข้อมูลอีกรายต้องรอขณะที่ธุรกรรมแรกกำลังตัดสินใจ

```mermaid
flowchart TD
    A["ล็อก SKU ตามลำดับที่เรียงไว้"] --> B["ตรวจสอบสต็อกพร้อมขาย"] --> C["สร้างการจองที่ยังมีผล"]
```

[backend/apps/inventory/infrastructure/persistence/repositories.py · L134–141](../../../backend/apps/inventory/infrastructure/persistence/repositories.py#L134-L141)

```python
sorted_lines = sorted(lines, key=lambda item: str(item.sku_id))
sku_ids = [line.sku_id for line in sorted_lines]
locked_records = {
    rec.sku_id: rec
    for rec in StockItemModel.objects.select_for_update()
    .filter(sku_id__in=sku_ids)
    .order_by("sku_id")
}
```

การเรียงลำดับตาม SKU ทำให้ตะกร้าสินค้าที่แย่งกันซื้อมีลำดับการล็อกเดียวกัน ช่วยลดความเสี่ยงของการเกิด deadlock จำนวนสินค้าคงเหลือที่แสดงบนหน้าสินค้าเป็นเพียงข้อมูลที่สังเกตได้ในเวลาก่อนหน้านั้นเท่านั้น

[backend/apps/inventory/infrastructure/persistence/repositories.py · L192–198](../../../backend/apps/inventory/infrastructure/persistence/repositories.py#L192-L198)

```python
for res in active_res:
    item_rec = locked_items[res.stock_item_id]
    updated = InventoryMapper.stock_to_domain(item_rec).commit_reservation(res.quantity)
    item_rec.reserved_qty = updated.reserved_qty
    item_rec.save(update_fields=["reserved_qty", "updated_at"])
    res.status = ReservationStatus.COMMITTED.value
    res.save(update_fields=["status", "updated_at"])
```

การชำระเงินจะตัดยอดการจองที่ยังมีผลและลดจำนวนที่จองไว้ ส่วนการปล่อยคืนจะคืนจำนวนสินค้ากลับไปยังสต็อกพร้อมขาย ทั้งสองเส้นทางจะดึงรายการจองที่ยังมีผลมาก่อนทำการเปลี่ยนแปลง

## ความล้มเหลวและการกู้คืน

ตะกร้าสินค้าขนาดใหญ่ที่มีรายการซ้อนทับกันอาจต้องรอ หากเกิดความขัดแย้งจำเป็นต้องตรวจสอบตะกร้าใหม่อีกครั้ง [การทดสอบภาวะพร้อมกัน](concurrency.md) จะส่งผู้ซื้อ 14 คนมาแย่งสินค้า 10 ชิ้น และตรวจว่าสำเร็จพอดี 10 คน โดยการทดสอบนี้ไม่ได้วัด throughput

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด จากนั้นลองไล่ดู fixture แบบหลายร้านค้าตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [คำขอสั่งซื้อซ้ำ](../concept/retries.md) · ถัดไป · [คำขอจำนวนมากพร้อมกัน](../concept/concurrency.md)
