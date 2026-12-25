# ข้อความที่ยังไม่ได้อ่าน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/notification-bell.md) · มาร์เก็ตเพลส

## ทำไมการกดเปิดกระดิ่งถึงทำให้จำนวนข้อความที่ยังไม่ได้อ่านเปลี่ยนไป?

ข้อความอาจถูกบันทึกอยู่ใน PostgreSQL แล้วในขณะที่มะลิยังเห็นตัวเลขเก่าอยู่ กระดิ่งแจ้งเตือนจะดึงภาพรวมกล่องข้อความล่าสุดเมื่อถูกกดเปิด และทุกครั้งที่เซิร์ฟเวอร์บอกว่ามีข่าวใหม่

```mermaid
flowchart TD
    A["เปิดกระดิ่ง"] --> B["ร้องขอฟีดปัจจุบัน"] --> C["แทนที่ตัวเลขและรายการ"]
    D["เซิร์ฟเวอร์: มีบางอย่างเปลี่ยน"] --> B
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

## ข้อความใหม่แสดงขึ้นมาโดยไม่ต้องโหลดหน้าใหม่ได้อย่างไร?

เบราว์เซอร์เปิดคำขอหนึ่งรายการไปที่ `/notifications/stream/` ค้างไว้ และเซิร์ฟเวอร์จะเขียนหนึ่งบรรทัดลงไปเมื่อมีข่าว วิธีนี้เรียกว่า *server-sent events* worker ที่บันทึกการแจ้งเตือนอาจทำงานคนละเครื่องกับคำขอที่เปิดค้างไว้ จึงใช้ Redis ส่งข่าวระหว่างกัน

```mermaid
sequenceDiagram
    participant W as worker
    participant R as Redis
    participant L as บริการ live
    participant B as เบราว์เซอร์
    B->>L: GET /notifications/stream/ (เปิดค้างไว้)
    W->>W: บันทึกการแจ้งเตือน
    W->>R: ประกาศว่าผู้ใช้คนนี้มีการเปลี่ยนแปลง
    R->>L: changed
    L->>B: data: changed
    B->>B: โหลดฟีดและแสดงป๊อปอัป
```

[backend/apps/notifications/infrastructure/live_updates.py · L107–120](../../../backend/apps/notifications/infrastructure/live_updates.py#L107-L120)

```python
async with hub.listen(user_id) as news:
    while (seconds_left := until - time.time()) > 0:
        try:
            async with asyncio.timeout(min(HEARTBEAT_SECONDS, seconds_left)):
                await news.wait()
        except TimeoutError:
            if not hub.is_connected:
                return
            yield b": still here\n\n"  # finds out about browsers that are gone
            continue
        if not hub.is_connected:
            return
        news.clear()
        yield b"data: changed\n\n"
```

สิ่งที่ส่งผ่านทางนี้มีเพียงคำว่า “changed” ส่วนข้อความจริงมาจาก PostgreSQL เสมอ สัญญาณที่หายไปจึงไม่ทำให้การแจ้งเตือนหาย

คำขอที่เปิดค้างไว้จะกินหนึ่ง thread ของเว็บเซิร์ฟเวอร์ปกติซึ่งมีเพียง 8 thread ใน production จึงให้บริการ `live` รับหน้าที่นี้แทน โดยรันโค้ดเดียวกันบนเซิร์ฟเวอร์แบบ async ที่หนึ่งโปรเซสรอเบราว์เซอร์จำนวนมากได้ การเปิดสตรีม 300 รายการบนโน้ตบุ๊กใช้หน่วยความจำราว 150 MB และร้านยังตอบได้ใน 21 ms

## ความล้มเหลวและการกู้คืน

สตรีมจะจบลงเมื่อ access token หมดอายุ แล้วเบราว์เซอร์จะเชื่อมต่อใหม่ด้วยโทเค็นใหม่ หากเซิร์ฟเวอร์ส่งข่าวเองไม่ได้ (เครื่องพัฒนา หรือเมื่อ `live` หรือ Redis หยุดทำงาน) เบราว์เซอร์จะถามทุก 30 วินาทีแทน แท็บที่ถูกซ่อนจะตัดการเชื่อมต่อและตามข่าวเมื่อกลับมาแสดงอีกครั้ง หากการรีเฟรชล้มเหลว การปิดแล้วเปิดใหม่จะช่วยดึงสถานะปัจจุบันได้ การทดสอบ smoke test บนเบราว์เซอร์แบบแยกส่วนได้ตรวจสอบข้อความยืนยันการชำระเงินหลังจากเปิดเมนูนี้แล้ว ส่วนสิทธิ์ความเป็นเจ้าของในการอ่านเป็นหน้าที่แยกต่างหากของฝั่ง API

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3 tests/wave7/test_live_notifications.py` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด

ที่เกี่ยวข้อง · [เอกสารอ้างอิง REST API](../api/api-reference.md)

---

ก่อนหน้า · [อีเมลแจ้งเตือนคำสั่งซื้อ](order-emails.md) · ถัดไป · [การวิเคราะห์ข้อมูลมาร์เก็ตเพลส](analytics.md)
