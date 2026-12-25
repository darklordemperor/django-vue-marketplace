# การวิเคราะห์ข้อมูลมาร์เก็ตเพลส

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/analytics.md) · มาร์เก็ตเพลส

## ทำไมแดชบอร์ดผู้ขายถึงแสดงยอดไม่ตรงกับกระเป๋าเงิน?

ดาวมองเห็นรายได้ที่ชำระเงินแล้วตั้งแต่ก่อนจัดส่งถึงมือ แดชบอร์ดสรุปภาพรวมกิจกรรมคำสั่งซื้อ ในขณะที่กระเป๋าเงินบันทึกรายได้ที่รับรู้แล้วและการถอนเงิน ทั้งสองส่วนใช้ขอบเขตเวลาและสถานะที่ต่างกัน

```mermaid
flowchart TD
    A["ข้อมูลคำสั่งซื้อ"] --> B["ตัวกรองสถานะ"] --> C["ยอดรวมบนแดชบอร์ด"]
```

[backend/apps/orders/infrastructure/persistence/repositories.py · L261–271](../../../backend/apps/orders/infrastructure/persistence/repositories.py#L261-L271)

```python
settled_statuses = [
    FulfillmentStatus.PROCESSING.value,
    FulfillmentStatus.PACKED.value,
    FulfillmentStatus.SHIPPED.value,
    FulfillmentStatus.DELIVERED.value,
]
agg = SellerSubOrderModel.objects.filter(store_id=store_id).aggregate(
    gross_revenue=models.Sum(
        "subtotal_satang",
        filter=models.Q(fulfillment_status__in=settled_statuses),
    ),
```

คิวรีของผู้ขายจะกรองยอดรวมย่อยของการจัดส่งเฉพาะร้านค้านั้นและเลือกเฉพาะสถานะการจัดส่งที่เข้าเงื่อนไข ส่วนค่าธรรมเนียมและการถอนเงินเป็นเหตุการณ์แยกต่างหากในบัญชีแยกประเภท

[backend/apps/orders/infrastructure/persistence/repositories.py · L310–316](../../../backend/apps/orders/infrastructure/persistence/repositories.py#L310-L316)

```python
agg = OrderModel.objects.aggregate(
    paid_gmv=models.Sum(
        "total_satang",
        filter=models.Q(status=OrderStatus.PAID.value),
    ),
    total=models.Count("id"),
    paid=models.Count("id", filter=models.Q(status=OrderStatus.PAID.value)),
```

ยอดขายรวมของแพลตฟอร์ม (GMV) คำนวณจากคำสั่งซื้อหลักที่ชำระเงินแล้ว การรวมยอดเดียวกันนี้ยังนับรายการที่รอชำระเงินและที่เลยกำหนดด้วย คำสั่งซื้อที่มีหลายร้านค้าจะถูกนับเป็นคำสั่งซื้อหลักหนึ่งรายการ

## ความล้มเหลวและการกู้คืน

การคืนเงินบางส่วนอาจทำให้คำสั่งซื้อหลักยังคงสถานะชำระเงินแล้ว ไม่ควรกระทบยอดบัญชีแยกประเภทจากยอดรวมนี้เพียงอย่างเดียว ควรเปรียบเทียบส่วนลดของการจัดส่ง สถานะการจัดส่ง รายการคืนเงิน และคำขอถอนเงินที่ค้างอยู่ของร้านค้าเดียวกันร่วมด้วย

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase4` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองเปรียบเทียบ assertion ของแคช การหมดอายุ การวิเคราะห์ข้อมูล และขนาดข้อมูลกับส่วนที่เกี่ยวข้องข้างต้น

ที่เกี่ยวข้อง · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)

---

ก่อนหน้า · [ข้อความที่ยังไม่ได้อ่าน](../concept/notification-bell.md) · ถัดไป · [โครงสร้างพื้นฐานในเครื่อง](../infrastructure/infra-overview.md)
