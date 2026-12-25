# คำขอจำนวนมากพร้อมกัน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/concurrency.md) · มาร์เก็ตเพลส

## ทำไมโค้ดที่เขียนถูกต้องถึงยังขายตะกร้าเดียวซ้ำสองครั้งได้?

บั๊กประเภทนี้ส่วนใหญ่มักมีรูปแบบเดียวกันคือ **อ่าน ตัดสินใจ เขียน** (read, decide, write) แต่ละคำขอทำงานถูกต้องเมื่ออยู่ลำพัง ปัญหาจะเกิดขึ้นเมื่อคำขอที่สองเข้ามาอ่านข้อมูลก่อนที่คำขอแรกจะเขียนเสร็จ

```mermaid
sequenceDiagram
  participant A as แท็บ A
  participant D as PostgreSQL
  participant B as แท็บ B
  A->>D: อ่านตะกร้า (กาน้ำร้อน 1 ใบ)
  B->>D: อ่านตะกร้า (กาน้ำร้อน 1 ใบ)
  A->>D: บันทึกคำสั่งซื้อ และล้างตะกร้า
  B->>D: บันทึกคำสั่งซื้อ และล้างตะกร้า
  Note over A,B: เกิดสองคำสั่งซื้อจากตะกร้าเดียว
```

การใช้ transaction เพียงอย่างเดียวไม่สามารถหยุดปัญหานี้ได้ เพราะ transaction ทำให้คำขอเดียวทำงานแบบสำเร็จทั้งหมดหรือไม่ทำเลย (all-or-nothing) ระดับเริ่มต้นของ PostgreSQL อย่าง Read Committed ยังยอมให้คำขออื่นอ่านค่าเก่าในระหว่างนั้นได้

## เครื่องมือที่ 1: ล็อกแถวข้อมูลที่ทุกคนใช้ร่วมกัน

[backend/apps/orders/application/use_cases/place_order.py · L70–78](../../../backend/apps/orders/application/use_cases/place_order.py#L70-L78)

```python
# Locked first, so a double click or second tab waits and then finds the first
# one's order, or an empty cart
self._cart_port.lock_cart(cmd.buyer_user_id)
existing = self._order_repo.get_by_idempotency_key(
    buyer_user_id=cmd.buyer_user_id,
    idempotency_key=cleaned_key,
)
if existing is not None:
    return OrderDetailResult.from_entity(existing)
```

ผู้ที่มาทีหลังจะต้องรอที่ล็อก และจะทำงานต่อเมื่อรายแรก commit แล้ว จึงได้อ่านสถานะใหม่ หากใช้คีย์เดียวกันจะพบคำสั่งซื้อแรกแล้วส่งคืนกลับไป แต่หากใช้คีย์อื่นจะพบว่าตะกร้าว่างเปล่า

ตำแหน่งของการล็อกมีความสำคัญมาก การล็อกหลังจากอ่านข้อมูลไปแล้วไม่ได้ช่วยป้องกันอะไร แนวคิดเดียวกันนี้ยังใช้ป้องกันสต็อก คำสั่งซื้อ คูปอง และ[ที่อยู่เริ่มต้น](addresses.md)

## เครื่องมือที่ 2: ล็อกแนวคิดที่ไม่ได้มีแถวข้อมูลโดยตรง

[backend/apps/payouts/infrastructure/persistence/repositories.py · L57–67](../../../backend/apps/payouts/infrastructure/persistence/repositories.py#L57-L67)

```python
def _lock_wallet(store_id: UUID) -> None:
    """One withdrawal or approval at a time per store, until the transaction ends.

    An approval moves money from the requests table to the ledger. Without this lock a
    balance read halfway through would find the withdrawal in neither.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            [f"payout-wallet:{store_id}"],
        )
```

ยอดเงินคงเหลือของผู้ขายไม่ได้ถูกเก็บไว้เป็นค่าเดียว แต่คำนวณรวมมาจากสองตารางคือบัญชีแยกประเภท (ledger) และคำขอถอนเงินที่รออนุมัติ การอนุมัติจะย้ายเงินจากตารางหนึ่งไปยังอีกตารางหนึ่ง การล็อกแถวที่มีอยู่เดิมจึงไม่พอ เพราะการอนุมัติจะ**เพิ่มแถวใหม่**ลงใน ledger ด้วย Advisory lock คือการล็อกตามชื่อที่เรากำหนดขึ้นเอง ในที่นี้คือกระเป๋าเงินของร้านค้า ซึ่งจะได้ผลก็ต่อเมื่อผู้เขียนทุกรายร้องขอล็อกนี้เหมือนกัน ดังนั้นทั้งการขอถอนเงินและการอนุมัติจึงต้องขอล็อกนี้ทั้งคู่

## เครื่องมือที่ 3: ให้กฎ unique เป็นผู้ตัดสิน

[backend/apps/catalog/infrastructure/persistence/repositories.py · L147–150](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L147-L150)

```python
taken = self.find_existing_sku_code({spec.sku_code for spec in skus})
if taken is None:
    raise
raise DuplicateSkuCodeError(taken) from exc
```

สำหรับค่าที่ยังไม่มีใครเป็นเจ้าของ เช่น รหัส SKU ใหม่ จะยังไม่มีแถวข้อมูลให้ล็อก กฎ unique ของฐานข้อมูลจะเป็นผู้ตัดสินผู้ชนะ โค้ดเพียงแค่ดักจับข้อผิดพลาดนั้นแล้วแปลงเป็น 409 ที่ชัดเจนแทนที่จะเป็น 500

## ควรเลือกใช้เครื่องมือใด?

| สถานการณ์ | สิ่งที่ควรใช้ |
| :--- | :--- |
| ทุกคนแก้ไขแถวข้อมูลเดียวกัน | ล็อกแถวข้อมูล (Row lock) ก่อนทำการอ่าน |
| ค่าถูกคำนวณรวมจากหลายแถวหรือหลายตาราง | Advisory lock ตามชื่อที่กำหนด |
| สองคำขอสร้างสิ่งใหม่ที่ซ้ำกัน | กฎ unique แล้วดักจับพร้อมอธิบายข้อผิดพลาด |
| หนึ่งคำขอต้องใช้หลายล็อก | ใช้ลำดับการล็อกเดียวกันทุกที่ มิฉะนั้นอาจรอซึ่งกันและกันไม่รู้จบ (deadlock) ขั้นตอนเช็กเอาต์จะล็อกตะกร้า สต็อกตาม SKU รายการแฟลชเซล แล้วจึงล็อกคูปอง |

## ความล้มเหลวและการกู้คืน

ปัญหา race condition หกจุดในโปรเจกต์นี้เคยให้ผลลัพธ์ผิดหรือเกิดข้อผิดพลาดจากเซิร์ฟเวอร์จนกระทั่งมีการเขียนทดสอบ จุดที่ร้ายแรงที่สุดเคยทำให้ผู้ขายที่มีรายได้ 95,000 สตางค์สามารถถอนเงินได้ถึง 110,000 สตางค์ การอ่านโค้ดเพียงอย่างเดียวก็ไม่เพียงพอเช่นกัน เพราะ deadlock จุดหนึ่งที่เคยสงสัยไว้กลับพิสูจน์ได้ว่าเกิดขึ้นไม่ได้จริง

การล็อกทำให้คำขออื่นต้องรอ จึงควรกันงานที่ช้าออกไปนอกขอบเขตการล็อก การเรียกผู้ให้บริการชำระเงินและการส่งอีเมลจึงทำโดย [worker](../infrastructure/redis-and-celery.md) หลังจาก commit แล้ว

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave6/test_concurrency.py` แต่ละคำขอจะได้เธรดและการเชื่อมต่อฐานข้อมูลของตัวเอง สำหรับการจำลอง race condition มี [ตัวช่วยทดสอบ](../../../backend/tests/wave6/test_concurrency.py) ที่หยุดคำขอทั้งสองไว้ก่อนคำสั่ง SQL ที่เลือก เพื่อให้ race เกิดขึ้นทุกครั้งโดยไม่อาศัยดวง หากต้องการเห็นการทดสอบล้มเหลว ให้ลองลบบรรทัด `lock_cart` ออกแล้วรันใหม่อีกครั้ง

การทดสอบเหล่านี้พิสูจน์ความถูกต้องของผลลัพธ์ ไม่ใช่ความเร็ว หากต้องการวัด throughput และ tail latency บนระบบทดสอบในเครื่อง ดูที่ [การทดสอบโหลดและความเร็วพร้อมกัน](../development/load-testing.md)

ที่เกี่ยวข้อง · [การจองสต็อกและการล็อก](stock.md) · [คำขอสั่งซื้อซ้ำ](retries.md)

---

ก่อนหน้า · [การจองสต็อกและการล็อก](stock.md) · ถัดไป · [การจัดสรรส่วนลดคูปอง](coupons.md)
