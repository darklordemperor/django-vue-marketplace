# ดัชนีเอกสาร (ภาษาไทย)

[English](../README.md) · [หน้าหลักและวิธีติดตั้ง](../../README.th.md) · [คู่มือเดินเรื่องฝั่งธุรกิจ](concepts.md) · [ประวัติการตรวจสอบ](../TASK_LOG.md)

| หมวดหมู่ | คู่มือ |
| --- | --- |
| ระบบตลาดออนไลน์ | [ภาพรวมโดเมน](concept/domain-overview.md) · [ข้อมูลประจำตัวบัญชี](concept/credentials.md) · [การเข้าสู่ระบบและต่ออายุโทเค็น](concept/session.md) · [การอนุมัติร้านค้าและความเป็นเจ้าของ](concept/vendor-approval.md) |
| ระบบตลาดออนไลน์ | [การค้นหาและคำแนะนำอัตโนมัติ](concept/search.md) · [ตัวกรองคุณสมบัติสินค้า](concept/filters.md) · [การแบ่งหน้าและโหลดด้วย Cursor](concept/pagination.md) · [รูปภาพสินค้า](concept/images.md) |
| ระบบตลาดออนไลน์ | [การแก้ไขสินค้า](concept/product-editing.md) · [การนำเข้าสินค้าด้วย CSV](concept/csv-import.md) · [รายการโปรดและการแจ้งเตือนสินค้าเข้า](concept/wishlist.md) · [ตะกร้าผู้เยี่ยมชมและการรวมตะกร้า](concept/cart.md) · [สมุดที่อยู่จัดส่ง](concept/addresses.md) · [ข้อมูลร้านและค่าจัดส่ง](concept/shipping.md) |
| ระบบตลาดออนไลน์ | [การชำระเงินแบบอะตอมมิก](concept/checkout.md) · [คำขอสั่งซื้อซ้ำและ Idempotency](concept/retries.md) · [การจองสต็อกและการล็อก](concept/stock.md) · [คำขอพร้อมกันหลายรายการ](concept/concurrency.md) · [การจัดสรรคูปองส่วนลด](concept/coupons.md) |
| ระบบตลาดออนไลน์ | [โควต้าแฟลชเซล](concept/flash-sales.md) · [การชำระเงินจำลองและ Stripe](concept/payments.md) · [สถานะคำสั่งซื้อและการจัดส่ง](concept/state-machines.md) · [การหมดอายุคำสั่งซื้อที่ยังไม่ชำระ](concept/expiry.md) |
| ระบบตลาดออนไลน์ | [การยกเลิกและการคืนเงิน](concept/refunds.md) · [รีวิวจากผู้ซื้อจริง](concept/reviews.md) · [การคืนสินค้าและข้อพิพาท](concept/disputes.md) · [ค่าคอมมิชชันและการจ่ายเงินผู้ขาย](concept/payouts.md) |
| ระบบตลาดออนไลน์ | [การส่งการแจ้งเตือนผ่าน Outbox](concept/inbox.md) · [อีเมลแจ้งเตือนคำสั่งซื้อ](concept/order-emails.md) · [ข้อความที่ยังไม่อ่าน](concept/notification-bell.md) · [การวิเคราะห์ข้อมูลตลาด](concept/analytics.md) · [ประวัติการทำงานของแอดมิน](concept/admin-history.md) |
| สถาปัตยกรรม | [Clean Architecture](architecture/clean-architecture.md) · [โครงสร้าง Backend](architecture/backend-structure.md) · [การสื่อสารข้ามโมดูล](architecture/cross-module-communication.md) · [โครงสร้าง Frontend](architecture/frontend-structure.md) |
| สถาปัตยกรรม | [การโหลดเส้นทางและ Route Guards](architecture/navigation.md) · [การแสดงผลและการเข้าถึง (a11y)](architecture/display.md) · [การเลือกด้วยคีย์บอร์ด](architecture/keyboard.md) · [การเลื่อนโหลดไม่สิ้นสุด](architecture/infinite-scroll.md) |
| สถาปัตยกรรม | [สถานะตะกร้าร่วมกัน](architecture/cart-state.md) |
| API | [เอกสารอ้างอิง REST API](api/api-reference.md) · [ความคลาดเคลื่อนของ Schema และ TypeScript](api/contracts.md) · [ข้อผิดพลาด HTTP และการกู้คืน](api/errors.md) |
| โครงสร้างพื้นฐาน | [ภาพรวมโครงสร้างพื้นฐาน](infrastructure/infra-overview.md) · [การตรวจสุขภาพระบบและการวินิจฉัย](infrastructure/health.md) · [สภาพแวดล้อมบนเครื่อง](infrastructure/local-environment.md) · [การรันบนเซิร์ฟเวอร์จริง](infrastructure/production.md) · [การสำรองข้อมูลและกู้คืนอัตโนมัติ](infrastructure/backups.md) |
| โครงสร้างพื้นฐาน | [สคีมา PostgreSQL](infrastructure/postgresql.md) · [การจำกัดเวลาฐานข้อมูลและ 503](infrastructure/database-timeouts.md) · [ต้นทุนคิวรีหน้าแคตตาล็อก](infrastructure/query-cost.md) · [Redis และ Celery](infrastructure/redis-and-celery.md) · [การล้างข้อมูลอัตโนมัติรายคืน](infrastructure/cleanup.md) · [แคชหมวดหมู่และตัวกรอง](infrastructure/cache.md) |
| การพัฒนา | [การทดสอบและ Quality Gates](development/testing-and-quality-gates.md) · [การทดสอบโหลดและความเร็ว](development/load-testing.md) · [การเพิ่มฟีเจอร์ใหม่](development/adding-a-feature.md) |

[บันทึกงาน (Task Log)](../TASK_LOG.md) เก็บประวัติงานที่ทำและตรวจสอบแล้ว โดยรายการใหม่สุดอยู่ท้ายสุด ทั้งนี้ให้ยึดโค้ดและผลการตรวจสอบปัจจุบันเป็นหลักเหนือชื่องานย้อนหลัง
