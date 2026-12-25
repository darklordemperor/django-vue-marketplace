# การแสดงผลและการเข้าถึง

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/display.md)

## ทำไมหน้าร้านจำธีมมืดได้ แต่รีเซ็ตตัวนับถอยหลังใหม่?

การเลือกธีมเป็นค่าที่ผูกกับเบราว์เซอร์ ส่วนตัวจับเวลาดีลผูกกับคอมโพเนนต์ที่กำลังเมาท์อยู่ Vue จึงจัดการอายุการใช้งานของค่าทั้งสองต่างกัน

```mermaid
flowchart TD
    A["ค่าที่บันทึกไว้"] --> B["ธีมของเอกสาร"] --> C["สีของคอมโพเนนต์ส่วนกลาง"]
```

[frontend/src/core/theme/useTheme.ts · L17–26](../../../frontend/src/core/theme/useTheme.ts#L17-L26)

```ts
try {
  const saved = localStorage.getItem(THEME_STORAGE_KEY)
  if (saved === 'light' || saved === 'dark') {
    resolved = saved
  } else if (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-color-scheme: dark)').matches
  ) {
    resolved = 'dark'
```

ค่าโหมดสว่างหรือโหมดมืดที่บันทึกไว้จะมาก่อนค่าของระบบปฏิบัติการ จากนั้นธีมจะอัปเดตลงบนเอกสาร ส่วน [สกุลเงิน](../../../frontend/src/core/format/money.ts) ใช้รูปแบบเงินบาทไทยในทั้งสองภาษา

ปุ่ม **ไทย / EN** ใช้สลับภาษาของส่วนติดต่อผู้ใช้ ค่าที่ผู้ใช้เลือกไว้จะมาก่อน หากยังไม่ได้เลือก เบราว์เซอร์ภาษาไทยจะได้ภาษาไทย ส่วนภาษาอื่นจะได้ภาษาอังกฤษ [ข้อความแปล](../../../frontend/src/core/i18n/th.ts) ใช้ประโยคภาษาอังกฤษเป็นคีย์: หากเขียน `t('Add to Cart')` การตรวจไทป์จะไม่ผ่านจนกว่าจะมีคำแปลภาษาไทย เซิร์ฟเวอร์จะตอบกลับเป็นภาษาอังกฤษเสมอ โดย `tMessage` ทำหน้าที่แปลประโยค และ `tLabel` แปลรหัสสถานะ ส่วนข้อความที่ไม่รู้จักจะแสดงตามที่ได้รับมา ข้อมูลสินค้าและอีเมลจะไม่ถูกแปล

[frontend/src/features/catalog/presentation/composables/useCountdown.ts · L7–15](../../../frontend/src/features/catalog/presentation/composables/useCountdown.ts#L7-L15)

```ts
onMounted(() => {
  timer = setInterval(() => {
    nowMs.value = Date.now()
  }, 1000)
})

onUnmounted(() => {
  if (timer !== null) clearInterval(timer)
})
```

ตัวจับเวลาจะอัปเดตทุกหนึ่งวินาทีและล้าง interval ออกเมื่อคอมโพเนนต์ถูก unmount วินาทีที่เหลือจะคำนวณจากเวลาเป้าหมาย อย่างไรก็ตาม เซิร์ฟเวอร์ยังคงเป็นผู้ตัดสินสิทธิ์การซื้อในราคาโปรโมชัน

## ความล้มเหลวและการกู้คืน

เวลาของเครื่องที่คลาดเคลื่อน (clock skew) อาจทำให้ดีลที่หมดอายุแล้วยังค้างอยู่บนหน้าจอ ควรตรวจสอบการนำทางด้วยคีย์บอร์ด การแสดงโฟกัสที่มองเห็นได้ เลย์เอาต์หน้าจอแคบ และความต่างของสีในทั้งสองโหมดแยกกัน การทดสอบระดับคอมโพเนนต์ไม่ถือเป็นการตรวจสอบการเข้าถึง (accessibility audit) อย่างสมบูรณ์

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- useTheme` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [การโหลดเส้นทางและ Guards](../architecture/navigation.md) · ถัดไป · [การเลือกด้วยคีย์บอร์ด](../architecture/keyboard.md)
