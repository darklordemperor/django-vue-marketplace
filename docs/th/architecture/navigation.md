# การโหลดเส้นทางและ Guards

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/navigation.md)

## ทำไมบุ๊กมาร์กของพอร์ทัลบางครั้งจึงเปิดไปที่หน้าแรก?

การเปิดบุ๊กมาร์กในแท็บใหม่จะเริ่มต้นแอป Vue ใหม่ทั้งหมด Vue Router จะเลือกเลย์เอาต์ แปลความหน้าลูก และตรวจสอบว่าบัญชีปัจจุบันมีสิทธิ์เข้าถึงหน้านั้นหรือไม่

```mermaid
flowchart TD
    A["URL"] --> B["เลย์เอาต์ที่ตรงกัน"] --> C["การตัดสินใจของ Guard"] --> D["หน้าแบบ Lazy"]
```

[frontend/src/core/router/index.ts · L7–16](../../../frontend/src/core/router/index.ts#L7-L16)

```ts
export const appRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    component: StorefrontLayout,
    children: [
      {
        path: '',
        name: 'storefront-home',
        component: () => import('@/features/catalog/presentation/pages/ProductListPage.vue'),
      },
```

เส้นทางรากจะเรนเดอร์ ProductListPage ภายใน StorefrontLayout การ import เลย์เอาต์แบบ static จะโหลดมาตั้งแต่ต้น ส่วนการ import แบบ dynamic ช่วยให้ Vite แยกหน้าต่างๆ ออกเป็น chunk ย่อยได้

[frontend/src/core/router/guards.ts · L46–57](../../../frontend/src/core/router/guards.ts#L46-L57)

```ts
if (requiredRoles && requiredRoles.length > 0 && !authStore.hasRole(requiredRoles)) {
  // If user pressed Browser Back/Forward onto a portal from an earlier role session,
  // land them cleanly on Storefront Home instead of trapping Back history on 403.
  if (isHistoryPop) {
    return { path: '/', replace: true }
  }
  return {
    path: '/forbidden',
    query: { attempted: to.path },
    replace: true,
  }
}
```

หากบทบาทไม่ตรงสิทธิ์ระหว่างการกดย้อนกลับ/เดินหน้าในประวัติเบราว์เซอร์ ระบบจะพาไปหน้าแรก แต่ถ้าเข้าถึงโดยตรงแล้วบทบาทไม่ตรง ระบบจะพาไปหน้าห้ามเข้าถึง (`/forbidden`) ทั้งนี้สิทธิ์ฝั่งเซิร์ฟเวอร์ยังคงมีผลบังคับใช้แม้เปลี่ยนเส้นทางสำเร็จแล้วก็ตาม

## ความล้มเหลวและการกู้คืน

แท็บเบราว์เซอร์ที่เปิดค้างไว้นานอาจโหลดไฟล์ chunk ไม่สำเร็จ ควรตรวจสอบคำขอไฟล์ asset ก่อนสรุปว่าเป็นปัญหาเรื่องสิทธิ์ ปัจจุบันยังไม่มีนโยบายลองโหลด chunk ซ้ำโดยเฉพาะ

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- guards` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md) · ถัดไป · [การแสดงผลและการเข้าถึง](../architecture/display.md)
