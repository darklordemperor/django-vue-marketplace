# การคืนสินค้าและข้อพิพาท

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/disputes.md) · มาร์เก็ตเพลส

## ใครสามารถอนุมัติการคืนเงินหลังส่งสินค้าถึงมือแล้วได้?

มะลิได้รับกาน้ำร้อนที่ชำรุด ใบคำร้องขอคืนสินค้า (return ticket) จะบันทึกเหตุผลของเธอสำหรับรายการจัดส่งหนึ่งรายการ ผู้ขายสามารถตอบกลับได้ และผู้ดูแลระบบจะเป็นผู้ตัดสินใจ

```mermaid
flowchart TD
    A["พัสดุถึงมือแล้วหรือสูญหาย"] --> B["ใบคำร้องของผู้ซื้อ"] --> C["การตัดสินใจของแอดมิน"] --> D["ปฏิเสธหรือคืนเงิน"]
```

[backend/apps/orders/domain/entities.py · L190–196](../../../backend/apps/orders/domain/entities.py#L190-L196)

```python
def can_buyer_report_problem(self, *, now: datetime) -> bool:
    if self.fulfillment_status == FulfillmentStatus.SHIPPED:
        return now >= (self.shipped_at or self.created_at) + LOST_AFTER
    if self.fulfillment_status == FulfillmentStatus.DELIVERED:
        ends_at = self.return_window_ends_at
        return ends_at is None or now < ends_at
    return False
```

การเปิดใบคำร้องจะตรวจสอบวันที่เหล่านี้และปฏิเสธใบคำร้องซ้ำ การตอบกลับต้องมาจากร้านค้าที่เป็นเจ้าของรายการนั้น ผู้ดูแลระบบสามารถตัดสินใบคำร้องที่ยังเปิดอยู่หรือที่ผู้ขายตอบกลับแล้วได้

[backend/apps/orders/application/use_cases/disputes.py · L260–276](../../../backend/apps/orders/application/use_cases/disputes.py#L260-L276)

```python
# A lost parcel never came back to the shelf, and its seller was never paid
if target_sub.fulfillment_status == FulfillmentStatus.DELIVERED:
    sku_quantities: dict[UUID, int] = defaultdict(int)
    for item in target_sub.items:
        sku_quantities[item.sku_id] += item.quantity
    self._inventory_port.restock_refund(
        sku_quantities=dict(sku_quantities),
        actor_user_id=admin_user_id,
        reason=f"RMA dispute refund for {order.order_number}",
    )
    self._payout_port.record_refund_clawback(
        store_id=target_sub.store_id,
        sub_order_id=target_sub.id,
        goods_satang=target_sub.goods_paid_satang,
        shipping_fee_satang=target_sub.shipping_fee_satang,
        order_number=order.order_number,
    )
```

การอนุมัติจะคืนเงินทั้งหมดที่ผู้ซื้อจ่ายให้ร้านนั้นรวมค่าจัดส่ง หากพัสดุถึงมือแล้ว ระบบจะคืนสต็อกและบันทึก clawback ซึ่งเป็นการหักเงินคืนจากรายได้ของผู้ขายด้วย คำสั่งซื้อหลักจะเปลี่ยนสถานะเป็นคืนเงินแล้ว (refunded) ก็ต่อเมื่อรายการจัดส่งอื่นทั้งหมดอยู่ในสถานะสิ้นสุดแล้ว

## ถ้าพัสดุล่าช้าหรือไม่มาถึงเลยล่ะ?

| สิ่งที่เกิดขึ้น | สิ่งที่ผู้ซื้อทำได้ |
| --- | --- |
| แพ็กแล้วแต่ยังไม่ส่งภายใน 5 วันหลังสั่งซื้อ | [ยกเลิก](refunds.md)และรับเงินคืน |
| อยู่ระหว่างขนส่งครบ 14 วัน | แจ้งว่าสินค้าไม่มาถึง |
| ได้รับแล้วและเรียบร้อยดี | กด **ได้รับสินค้าแล้ว** ผู้ขายจะ[ได้รับเงินทันที](payouts.md) และหมดเวลาแจ้งปัญหา |
| ได้รับแล้วแต่มีปัญหา | แจ้งภายใน 7 วันหลังได้รับ |

พัสดุที่สูญหายจะได้รับเงินคืนโดยไม่คืนสต็อก เพราะไม่มีสินค้ากลับมา และไม่มี clawback เพราะผู้ขายยังไม่เคยได้รับเงินก้อนนั้น

พัสดุที่คิดว่าหายอาจมาถึงในภายหลัง หากแอดมินปฏิเสธคำร้องไปแล้วและต่อมาพัสดุมาถึงในสภาพเสียหาย ผู้ซื้อเปิดใบคำร้องได้อีกหนึ่งใบ กรณีอื่นๆ แต่ละรายการจัดส่งตัดสินได้เพียงครั้งเดียว

## ความล้มเหลวและการกู้คืน

ใบคำร้องที่ถูกปฏิเสธหรือตัดสินไปแล้วไม่สามารถนำมาตัดสินซ้ำได้ ควรตรวจสอบใบคำร้อง แถวข้อมูลการชำระเงิน และบัญชีแยกประเภท (ledger) ไปพร้อมกันก่อนจะสรุปว่าความล่าช้าของกล่องข้อความคือการคืนเงินที่ล้มเหลว

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave5 tests/wave8/test_order_problems.py` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ไฟล์ที่สองทดสอบทุกแถวของตารางด้านบน

ที่เกี่ยวข้อง · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md)

---

ก่อนหน้า · [รีวิวจากการซื้อที่ยืนยันแล้ว](../concept/reviews.md) · ถัดไป · [ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย](../concept/payouts.md)
