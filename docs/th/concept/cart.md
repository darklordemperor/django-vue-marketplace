# ตะกร้าผู้เยี่ยมชมและการเข้าสู่ระบบ

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/cart.md) · Marketplace

## จะเกิดอะไรขึ้นเมื่อสินค้าชิ้นเดียวกันอยู่ในตะกร้าทั้งสองฝั่ง?

มะลิเพิ่มกาน้ำร้อนใบที่สองขณะยังไม่ได้เข้าสู่ระบบ เบราว์เซอร์จะเก็บรายการของผู้เยี่ยมชมไว้ในเครื่อง เมื่อเข้าสู่ระบบหรือสมัครสมาชิก ระบบจะให้ cart store รวมรายการเหล่านั้นเข้ากับตะกร้าในบัญชีของเธอ

```mermaid
flowchart TD
    A["รายการในเครื่อง"] --> B["รวมตะกร้าหลังยืนยันตัวตน"] --> C["จำนวนที่พร้อมขาย"]
```

[frontend/src/features/cart/presentation/stores/cart.store.ts · L66–77](../../../frontend/src/features/cart/presentation/stores/cart.store.ts#L66-L77)

```ts
async function mergeAfterAuth(): Promise<void> {
  isLoading.value = true
  errorMessage.value = null
  try {
    const { mergeGuestCartOnAuthUseCase } = getContainer()
    cartView.value = await mergeGuestCartOnAuthUseCase.execute()
  } catch {
    await loadCart()
  } finally {
    isLoading.value = false
  }
}
```

store จะส่งต่องานไปยัง use case สำหรับรวมตะกร้า หากเกิดข้อผิดพลาด ระบบจะลองโหลดตะกร้าจากเซิร์ฟเวอร์แทน ดังนั้นการเห็นตะกร้าแสดงผลได้เพียงอย่างเดียวจึงไม่ได้พิสูจน์ว่าการรวมตะกร้าสำเร็จ

[backend/apps/cart/application/use_cases/cart_operations.py · L215–228](../../../backend/apps/cart/application/use_cases/cart_operations.py#L215-L228)

```python
final_quantities: dict[UUID, int] = {}
for sku_id in all_ids:
    snap = sellable_map.get(sku_id)
    if snap is None or snap.available_qty <= 0:
        continue
    combined = merged_map.get(sku_id, 0) + guest_totals.get(sku_id, 0)
    clamped = min(MAX_CART_LINE_QTY, snap.available_qty, combined)
    if clamped > 0:
        final_quantities[sku_id] = clamped

cart = self._cart_repo.replace_items(
    user_id=cmd.user_id,
    quantities=final_quantities,
)
```

เซิร์ฟเวอร์จะรวมจำนวนตาม SKU ข้ามรายการที่ไม่พร้อมขาย และจำกัดจำนวนไว้ไม่เกินสต็อกที่มีอยู่และเพดาน 99 ชิ้นต่อรายการ ส่วนการปรับจำนวนตามปกติให้เป็นศูนย์จะเป็นการลบรายการนั้นออกจากตะกร้า

## ความล้มเหลวและการกู้คืน

การรวมตะกร้าไม่ได้จองสต็อกไว้ให้ ควรตรวจสอบจำนวนสินค้าอีกครั้งหลังเข้าสู่ระบบและก่อนกดสั่งซื้อ ไม่ควรส่งคำขอรวมตะกร้าแบบบวกเพิ่มซ้ำโดยไม่ตรวจสอบหลังจากไม่ได้รับคำตอบ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด จากนั้นลองไล่ดูฟิกซ์เจอร์แบบหลายผู้ขายตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [การแจ้งเตือนเมื่อสินค้าในรายการโปรดกลับมาพร้อมขาย](../concept/wishlist.md) · ถัดไป · [สถานะตะกร้าที่ใช้ร่วมกัน](../architecture/cart-state.md)
