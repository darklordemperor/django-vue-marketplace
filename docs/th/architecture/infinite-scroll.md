# การเลื่อนโหลดไม่สิ้นสุด (Infinite scroll)

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/infinite-scroll.md)

## ทำไมยังคงมีปุ่ม Load More อยู่?

หน้าแคตตาล็อกจะคอยจับตาดูจุดสังเกต (marker) ใกล้ด้านล่างของรายการ โดย Intersection Observer จะแจ้งเตือนเมื่อจุดสังเกตเข้าสู่ระยะมองเห็น ส่วนการกดโหลดเองยังคงมีประโยชน์เมื่อเบราว์เซอร์ไม่รองรับการสังเกตการณ์

```mermaid
flowchart TD
    A["จุดสังเกตเข้าสู่หน้าจอ"] --> B["ตรวจสอบคำขอที่กำลังทำงาน"] --> C["ต่อท้ายรายการชุดถัดไป"]
```

[frontend/src/features/catalog/presentation/composables/useIntersectionObserver.ts · L20–35](../../../frontend/src/features/catalog/presentation/composables/useIntersectionObserver.ts#L20-L35)

```ts
watch(
  targetRef,
  (el) => {
    disconnect()
    if (!el || typeof IntersectionObserver === 'undefined') return
    observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        onIntersect()
      }
    }, options)
    observer.observe(el)
  },
  { immediate: true },
)

onBeforeUnmount(disconnect)
```

composable นี้จะยกเลิกการเชื่อมต่อกับเป้าหมายเดิม ข้ามการทำงานในเบราว์เซอร์ที่ไม่รองรับ และคืนทรัพยากร observer ก่อน unmount แต่จะไม่ยกเลิกคำขอที่ถูกส่งออกไปแล้ว

[frontend/src/features/catalog/presentation/pages/ProductListPage.vue · L218–228](../../../frontend/src/features/catalog/presentation/pages/ProductListPage.vue#L218-L228)

```ts
async function loadMoreCursor(): Promise<void> {
  if (
    paginationMode.value !== 'cursor' ||
    !hasMoreCursor.value ||
    !nextCursor.value ||
    isLoadingMoreCursor.value ||
    isLoading.value
  ) {
    return
  }
  isLoadingMoreCursor.value = true
```

หน้าเว็บจะตรวจสอบโหมด สถานะการโหลด และเคอร์เซอร์ก่อนดึงข้อมูล แถวข้อมูลที่ได้กลับมาจะถูกต่อท้ายเข้ากับรายการที่แสดงอยู่ โดยการ์ดสินค้าใช้รหัสสินค้า (product ID) เป็นคีย์

## ความล้มเหลวและการกู้คืน

วิธีนี้เป็นการเรนเดอร์แบบสะสม (cumulative rendering) การเปิดใช้งานนานๆ จะเก็บการ์ดเก่าค้างไว้ในหน้า ลองเปลี่ยนตัวกรองระหว่างที่การดึงข้อมูลทำงานช้าแล้วสังเกตว่ามีผลลัพธ์เก่าถูกต่อท้ายเข้ามาหรือไม่ และในเบราว์เซอร์ที่มีข้อมูล seed แล้ว ให้เปรียบเทียบการกดปุ่มกับการเลื่อนหน้าจอ

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- ProductListPage` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [การแบ่งหน้าและการโหลดด้วยเคอร์เซอร์](../concept/pagination.md) · ถัดไป · [รูปภาพสินค้า](../concept/images.md)
