# การแจ้งเตือนเมื่อสินค้าในรายการโปรดกลับมาพร้อมขาย

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/wishlist.md) · Marketplace

## ทำไมการเติมสต็อกครั้งที่สองจึงไม่ส่งการแจ้งเตือน?

มะลิขอรับการแจ้งเตือนเมื่อสินค้ากลับมาพร้อมขาย ตัวเลือกนี้ผูกอยู่กับตัวสินค้า แม้ว่าสต็อกจะเปลี่ยนแปลงทีละตัวเลือกสินค้า (SKU) ก็ตาม

```mermaid
flowchart TD
    A["ผู้ขายปรับสต็อก"] --> B["เปลี่ยนจากศูนย์เป็นพร้อมขาย"] --> C["ใช้สิทธิ์การติดตามแล้วปิดธง"] --> D["อีเวนต์เข้ากล่องข้อความ"]
```

[backend/apps/inventory/application/use_cases/adjust_stock.py · L54–63](../../../backend/apps/inventory/application/use_cases/adjust_stock.py#L54-L63)

```python
if (
    current.available_qty == 0
    and saved_item.available_qty > 0
    and self._restock_alert_port is not None
):
    self._restock_alert_port.notify_back_in_stock(
        sku_id=saved_item.sku_id,
        sku_code=saved_item.sku_code,
        product_name=saved_item.product_name,
    )
```

การปรับสต็อกของผู้ขายจะตรวจสอบการเปลี่ยนสถานะจากหมดเป็นพร้อมขายก่อนส่งแจ้งเตือน การเพิ่มจำนวนจากยอดคงเหลือที่มากกว่าศูนย์อยู่แล้วจะไม่เข้าเงื่อนไข

[backend/apps/catalog/infrastructure/persistence/repositories.py · L613–622](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L613-L622)

```python
    WishlistItemModel.objects.select_for_update()
    .filter(product_id=sku_rec.product_id, notify_back_in_stock=True)
    .values_list("id", "user_id")
)
if not entries:
    return (slug, ())
entry_ids = [eid for eid, _ in entries]
user_ids = tuple(uid for _, uid in entries)
WishlistItemModel.objects.filter(id__in=entry_ids).update(notify_back_in_stock=False)
return (slug, user_ids)
```

repository จะล็อกรายการติดตามที่ตรงเงื่อนไขและล้างค่าธง `notify_back_in_stock` ให้เป็นเท็จ รายการโปรดที่บันทึกไว้ยังคงอยู่ แต่หากต้องการรับแจ้งเตือนอีกครั้งจะต้องกดเปิดรับการแจ้งเตือนใหม่

## ความล้มเหลวและการกู้คืน

อย่าอนุมานว่าการปล่อยสต็อกจากการจองทุกกรณีจะวิ่งผ่านเส้นทางปรับสต็อกนี้ หากไม่พบข้อความแจ้งเตือน ให้ตรวจสอบการเปลี่ยนสถานะของ SKU การเปิดรับแจ้งเตือน และการประมวลผล outbox แยกทีละจุด

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave4` ผลลัพธ์ควรผ่านทั้งหมด ลองเปรียบเทียบคิวรีที่พิมพ์ผิดกับฟิกซ์เจอร์การแจ้งเตือนเมื่อสินค้าหมดสต็อก

ที่เกี่ยวข้อง · [การค้นหาและคำแนะนำอัตโนมัติ](../concept/search.md)

---

ก่อนหน้า · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md) · ถัดไป · [ตะกร้าผู้เยี่ยมชมและการเข้าสู่ระบบ](../concept/cart.md)
