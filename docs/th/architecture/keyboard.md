# การเลือกด้วยคีย์บอร์ด

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/keyboard.md)

## มะลิจะเลือกตัวเลือกโดยไม่ใช้เมาส์ได้อย่างไร?

คอมโพเนนต์ select แบบกำหนดเองจะแยกแถวที่ไฮไลต์อยู่ออกจากค่าที่ถูกเลือกจริง เพื่อให้ผู้ซื้อสามารถเลื่อนดูตัวเลือกและปิดรายการได้โดยไม่ไปเปลี่ยนตัวกรอง

```mermaid
flowchart TD
    A["ปุ่มลูกศรเปิดรายการ"] --> B["เลื่อนไฮไลต์"] --> C["กด Enter เพื่อเลือกค่า"]
```

[frontend/src/core/design-system/BaseSelect.vue · L78–87](../../../frontend/src/core/design-system/BaseSelect.vue#L78-L87)

```ts
if (event.key === 'ArrowDown') {
  event.preventDefault()
  if (!isOpen.value) {
    isOpen.value = true
    syncActiveIndex()
  } else if (props.options.length > 0) {
    activeIndex.value = (activeIndex.value + 1) % props.options.length
  }
  return
}
```

การกดลูกศรลงจะเปิดเมนูที่ค่าปัจจุบัน และเมื่อกดซ้ำจนถึงรายการสุดท้ายจะวนกลับไปที่ตัวเลือกแรก

[frontend/src/core/design-system/BaseSelect.vue · L100–106](../../../frontend/src/core/design-system/BaseSelect.vue#L100-L106)

```ts
if ((event.key === 'Enter' || event.key === ' ') && isOpen.value) {
  event.preventDefault()
  const candidate = props.options[activeIndex.value]
  if (candidate) {
    chooseOption(candidate.value)
  }
}
```

การกด Enter หรือ Space จะยืนยันตัวเลือกที่ไฮไลต์อยู่ ส่วน Escape จะปิดเมนู ตัวปุ่มเปิดเมนูจะเปิดเผยสถานะการขยาย (expanded state) และรายการจะเปิดเผยค่าที่ถูกเลือกไว้

## ความล้มเหลวและการกู้คืน

การขาดป้ายกำกับ (label) หรือโฟกัสที่หลุดหายยังคงทำให้ตัวควบคุมที่ทำงานได้ใช้งานยาก ลองกด Tab ไปที่ตัวกรอง เปิดรายการ กด Escape และยืนยันว่าค่าเดิมยังคงอยู่ จากนั้นทดสอบซ้ำบนหน้าจอขนาดแคบ

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- BaseSelect` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [การแสดงผลและการเข้าถึง](../architecture/display.md) · ถัดไป · [อ้างอิง REST API](../api/api-reference.md)
