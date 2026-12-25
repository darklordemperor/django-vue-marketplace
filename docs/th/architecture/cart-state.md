# สถานะตะกร้าร่วมกัน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/cart-state.md)

## ทำไมตัวเลขบนแถบด้านบนจึงเปลี่ยนไปเมื่ออยู่หน้าอื่น?

ป้ายจำนวนสินค้าในตะกร้าและหน้าเช็กเอาต์ใช้ Pinia store ร่วมกัน โดยมี reactive reference เก็บข้อมูลตะกร้าปัจจุบัน ค่าที่คำนวณต่อเนื่อง (derived values) จะอัปเดตทันทีเมื่อ reference เปลี่ยนแปลง

```mermaid
flowchart TD
    A["แก้ไขจำนวนสินค้า"] --> B["แทนที่มุมมองตะกร้า"] --> C["คำนวณป้ายจำนวนและยอดรวมใหม่"]
```

[frontend/src/features/cart/presentation/stores/cart.store.ts · L8–19](../../../frontend/src/features/cart/presentation/stores/cart.store.ts#L8-L19)

```ts
export const useCartStore = defineStore('cart', () => {
  const cartView = ref<CartView>(EMPTY_CART_VIEW)
  const isLoading = ref(false)
  // Until then an empty cart only means that nobody has asked the server yet
  const hasLoaded = ref(false)
  const errorMessage = ref<string | null>(null)

  const totalItems = computed(() => cartView.value.totalItems)
  const subtotalSatang = computed(() => cartView.value.subtotalSatang)
  const shippingFeeSatang = computed(() => cartView.value.shippingFeeSatang)
  const totalSatang = computed(() => cartView.value.totalSatang)
  const vendorGroups = computed(() => cartView.value.vendorGroups)
```

store จะคำนวณจำนวนชิ้น ยอดรวมย่อย และกลุ่มร้านค้าจากมุมมองตะกร้าเดียว พร้อมติดตามสถานะการโหลดและข้อความผิดพลาดแยกต่างหาก หน้าตะกร้าจะแสดงโครงร่างจนกว่า `hasLoaded` จะเป็น true จึงไม่บอกว่า "ว่าง" เร็วเกินไป

[frontend/src/features/orders/presentation/pages/CheckoutPage.vue · L122–133](../../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue#L122-L133)

```ts
const created = await placeOrderUseCase.execute({
  recipientName: recipientName.value,
  phone: phone.value,
  addressLine: addressLine.value,
  province: province.value,
  postalCode: postalCode.value,
  idempotencyKey: idempotencyKey.value,
  couponCode: appliedPreview.value?.couponCode,
  expectedTotalSatang: payableTotalSatang.value,
})
cartStore.resetLocalState()
await router.push(`/orders/${created.id}`)
```

เฉพาะคำขอสั่งซื้อที่สำเร็จแล้วเท่านั้นจึงจะสั่งรีเซ็ตสถานะฝั่งไคลเอนต์และนำทางไปยังหน้ารายละเอียดคำสั่งซื้อ ส่วนตะกร้าในฐานข้อมูลจะถูกล้างแยกต่างหากโดยฝั่งแบ็กเอนด์

## ความล้มเหลวและการกู้คืน

การไม่ได้รับคำตอบกลับจากเซิร์ฟเวอร์อาจทำให้ป้ายจำนวนสินค้าค้างเป็นค่าเก่า ควรโหลดตะกร้าและรายการคำสั่งซื้อใหม่ก่อนกดส่งซ้ำ การทดสอบ store จะตรวจสถานะ UI ด้วยตัวจำลอง จึงไม่สามารถยืนยันการ commit ในฐานข้อมูลได้

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- cart.store` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [ตะกร้าผู้เยี่ยมชมและการเข้าสู่ระบบ](../concept/cart.md) · ถัดไป · [ที่อยู่ที่บันทึกไว้](../concept/addresses.md)
