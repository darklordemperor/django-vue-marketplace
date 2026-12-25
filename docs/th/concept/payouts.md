# ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/payouts.md) · มาร์เก็ตเพลส

## ร้านค้าถอนเงินได้เท่าไรจากยอดขาย 300 บาท?

สำหรับยอดขายสุทธิที่จัดส่งสำเร็จแล้ว 30,000 สตางค์ ค่าธรรมเนียมจะอยู่ที่ 1,500 สตางค์ ร้านจึงได้รับ 28,500 สตางค์ ร้านถอนเงินก้อนนี้ได้หลังจัดส่งถึงมือครบ 7 วัน หรือถอนได้ทันทีเมื่อผู้ซื้อกด **ได้รับสินค้าแล้ว** (1 บาทเท่ากับ 100 สตางค์)

ค่าธรรมเนียมคิดจากราคาสินค้าเท่านั้น ส่วน[ค่าจัดส่ง](shipping.md)ร้านได้รับเต็มจำนวน

[![แผนภาพระบบ escrow และการหักค่าคอมมิชชัน 5 เปอร์เซ็นต์ในบัญชีแยกประเภท](../../concept/payout-escrow-flow.jpg)](../../concept/payout-escrow-flow.jpg)

```mermaid
flowchart TD
    A["ยอดขายที่จัดส่งถึงมือแล้ว"] --> B["รายการบัญชีแยกประเภทที่มีเครื่องหมายบวก/ลบ"] --> H["พักเงินไว้ไม่เกิน 7 วัน"] --> C["คำขอถอนเงินที่รออนุมัติ"] --> D["แอดมินอนุมัติการจ่ายเงิน"]
```

[backend/apps/payouts/domain/entities.py · L28–32](../../../backend/apps/payouts/domain/entities.py#L28-L32)

```python
def compute_platform_fee_satang(net_sale_satang: int) -> int:
    """Calculate 5% platform commission in exact integer satang."""
    if net_sale_satang <= 0:
        return 0
    return (net_sale_satang * PLATFORM_COMMISSION_BPS) // 10_000
```

แพลตฟอร์มคำนวณค่าธรรมเนียมแบบปัดลงเป็นจำนวนเต็มสตางค์ที่อัตรา 500 basis points บัญชีแยกประเภท (ledger) จะเก็บรายการที่มีเครื่องหมายบวกหรือลบแยกตามร้านค้า โดยไม่ได้แสดงบัญชีคู่ขนานอีกฝั่งในแต่ละรายการ

[backend/apps/payouts/infrastructure/persistence/repositories.py · L205–213](../../../backend/apps/payouts/infrastructure/persistence/repositories.py#L205-L213)

```python
self._lock_wallet(store_id)
*_, available = self._compute_balances(store_id)
if amount_satang <= 0:
    raise ValidationDomainError("Payout amount must be positive.")
if amount_satang > available:
    raise ConflictDomainError(
        f"Requested payout ({amount_satang} satang) exceeds available balance "
        f"({available} satang)."
    )
```

เมื่อมีคำขอถอนเงิน ระบบจะถือ[ล็อกกระเป๋าเงิน](concurrency.md)ของร้านค้านั้น แล้วนำยอดที่รออนุมัติและยอดที่พักไว้ไปหักออกจากยอดรวมในบัญชีแยกประเภท ยอดเงินที่ถอนได้จะมีค่าต่ำสุดที่ศูนย์ การอนุมัติจะลงรายการเดบิตการจ่ายเงิน ส่วนการปฏิเสธจะปลดปล่อยยอดที่รออนุมัติคืนกลับมา

## ทำไมเงินบางส่วนถึงถูกพักไว้?

ผู้ซื้อแจ้งปัญหาได้ภายใน 7 วันหลังได้รับสินค้า หากร้านถอนเงินไปก่อนแล้ว การคืนเงินจะทำให้กระเป๋าเงินติดลบและแพลตฟอร์มต้องจ่ายแทน

[backend/apps/payouts/infrastructure/persistence/repositories.py · L121–127](../../../backend/apps/payouts/infrastructure/persistence/repositories.py#L121-L127)

```python
held_sales = EarningsHoldModel.objects.filter(store_id=store_id).filter(
    models.Q(is_disputed=True) | models.Q(release_at__gt=datetime.now(UTC))
)
agg = PayoutLedgerEntryModel.objects.filter(
    store_id=store_id, sub_order_id__in=held_sales.values("sub_order_id")
).aggregate(net=models.Sum("signed_amount_satang"))
return max(0, int(agg["net"] or 0))
```

ยอดขายที่จัดส่งถึงมือแล้วแต่ละรายการมีหนึ่งแถวใน `payout_earnings_holds` พร้อมวันที่ปล่อยเงิน การปล่อยเงินไม่ต้องใช้งานเบื้องหลัง เพียงรอให้ถึงวันที่นั้น หากมี[ข้อพิพาท](disputes.md)ที่ยังเปิดอยู่ เงินจะถูกพักไว้จนกว่าแอดมินจะตัดสิน ไม่ว่าจะนานเท่าใด ส่วนยอดขายที่เกิดก่อนมีกฎนี้ไม่มีแถวดังกล่าว จึงไม่ถูกพักเงิน

## ความล้มเหลวและการกู้คืน

การคืนสินค้าในภายหลังอาจทำให้รายได้ลดลงหลังจากที่ผู้ขายส่งคำขอถอนเงินไปแล้ว ขั้นตอนการอนุมัติจะขอ[ล็อกกระเป๋าเงิน](concurrency.md)ของร้านค้าอีกครั้งและตรวจสอบยอดสุทธิในบัญชีแยกประเภทปัจจุบัน (`_compute_net_ledger`) หักด้วยยอดที่พักไว้ ก่อนลงรายการเดบิตจ่ายเงิน หากมีรายการหักเงินคืน (`refund_clawback`) ที่ทำให้รายได้ต่ำกว่ายอดที่ขอถอน การอนุมัติจะตอบกลับ `409 Conflict` เพื่อให้แอดมินปฏิเสธคำขอที่ล้าสมัยแทนที่จะทำให้กระเป๋าเงินติดลบ สถานะ Paid แสดงถึงการตัดยอดภายในระบบเท่านั้น ควรตรวจสอบบัญชีแยกประเภทก่อนนำไปใช้อ้างอิงเพื่อโอนเงินจริงภายนอก

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave5 tests/wave7/test_payout_approval.py tests/wave8/test_payout_hold.py` โดยคาดหวังให้ผ่านทั้งหมด รวมถึงกรณีที่การหักเงินคืน (refund clawback) บล็อกการอนุมัติคำขอถอนเงินที่ล้าสมัย

ที่เกี่ยวข้อง · [การนำเข้า CSV ของผู้ขาย](../concept/csv-import.md)

---

ก่อนหน้า · [การคืนสินค้าและข้อพิพาท](../concept/disputes.md) · ถัดไป · [การส่งการแจ้งเตือน](../concept/inbox.md)
