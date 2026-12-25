# ข้อความที่ยังไม่ได้อ่าน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/notification-bell.md) · มาร์เก็ตเพลส

## ทำไมการกดเปิดกระดิ่งถึงทำให้จำนวนข้อความที่ยังไม่ได้อ่านเปลี่ยนไป?

ข้อความอาจถูกบันทึกอยู่ใน PostgreSQL แล้วในขณะที่มะลิยังเห็นตัวเลขเก่าอยู่ กระดิ่งแจ้งเตือนจะดึงภาพรวมกล่องข้อความล่าสุดเมื่อถูกกดเปิด

```mermaid
flowchart TD
    A["เปิดกระดิ่ง"] --> B["ร้องขอฟีดปัจจุบัน"] --> C["แทนที่ตัวเลขและรายการ"]
```

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L51–57](../../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L51-L57)

```ts
async function toggleOpen(): Promise<void> {
  isOpen.value = !isOpen.value
  toast.value = null
  if (isOpen.value) {
    await refreshFeed()
  }
}
```

การเปิดเมนูจะกระตุ้นให้ดึงข้อมูลใหม่ คอมโพเนนต์ยังเฝ้าดูผู้ใช้ที่ลงชื่อเข้าใช้และโหลดข้อมูลตอน mount รวมถึงถอดตัวดักฟัง pointer บน document ออกก่อนถูกทำลาย

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L59–69](../../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L59-L69)

```ts
async function handleOpenItem(item: NotificationItem): Promise<void> {
  if (!item.isRead) {
    try {
      const { notificationRepository } = getContainer()
      await notificationRepository.markRead(item.id)
      unreadCount.value = Math.max(0, unreadCount.value - 1)
      items.value = items.value.map((n) => (n.id === item.id ? { ...n, isRead: true } : n))
    } catch {
      // ignore transient errors
    }
  }
```

การเปิดรายการที่ยังไม่ได้อ่านจะเรียก repository ก่อน แล้วจึงลดตัวเลขในฝั่งไคลเอนต์และอัปเดตแถวข้อมูลที่เกี่ยวข้อง ส่วนการทำเครื่องหมายว่าอ่านแล้วทั้งหมดเป็นการกระทำแยกต่างหาก

## ความล้มเหลวและการกู้คืน

คอมโพเนนต์นี้ไม่มีการสมัครรับข้อมูลแบบ push หากการรีเฟรชล้มเหลว การปิดแล้วเปิดใหม่จะช่วยดึงสถานะปัจจุบันได้ การทดสอบ smoke test บนเบราว์เซอร์แบบแยกส่วนได้ตรวจสอบข้อความยืนยันการชำระเงินหลังจากเปิดเมนูนี้แล้ว ส่วนสิทธิ์ความเป็นเจ้าของในการอ่านเป็นหน้าที่แยกต่างหากของฝั่ง API

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองดูการทดสอบเฉพาะทางสำหรับการแบ่งหน้าด้วย cursor การ rollback และความตรงกันของ schema

ที่เกี่ยวข้อง · [เอกสารอ้างอิง REST API](../api/api-reference.md)

---

ก่อนหน้า · [อีเมลแจ้งเตือนคำสั่งซื้อ](order-emails.md) · ถัดไป · [การวิเคราะห์ข้อมูลมาร์เก็ตเพลส](analytics.md)
