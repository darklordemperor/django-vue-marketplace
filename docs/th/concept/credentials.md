# ข้อมูลประจำตัวบัญชีผู้ใช้

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/credentials.md) · Marketplace

## ทำไมรหัสผ่านที่ถูกต้องจึงยังอาจเข้าสู่ระบบไม่สำเร็จ?

ผู้ซื้อที่ลงทะเบียนไว้แล้วจะสามารถเปิดเซสชันใหม่ได้ก็ต่อเมื่อบัญชีอยู่ในสถานะใช้งานอยู่ (active) เท่านั้น ตัวจัดการบัญชีใช้ฟังก์ชันตั้งรหัสผ่านของ Django และ repository จะตรวจสอบแฮชที่จัดเก็บไว้

```mermaid
flowchart TD
    A["อีเมลที่ปรับรูปแบบแล้ว"] --> B["ตรวจสอบแฮช"] --> C["บัญชีที่ยังใช้งานอยู่"] --> D["คู่โทเค็น"]
```

[backend/apps/accounts/infrastructure/persistence/repositories.py · L73–81](../../../backend/apps/accounts/infrastructure/persistence/repositories.py#L73-L81)

```python
"""Verify email + password hash without leaking inactive account existence."""
record = UserModel.objects.filter(email=email).first()
if record is None:
    # Hash anyway, so response time doesn't show whether the email is registered
    UserModel().set_password(raw_password)
    return None
if not record.check_password(raw_password):
    return None
return UserMapper.to_domain(record)
```

ทั้งกรณีที่ไม่พบอีเมลและกรณีที่รหัสผ่านไม่ตรงกันจะคืนค่าว่าไม่พบบัญชี จากนั้น use case การเข้าสู่ระบบจะแปลงผลลัพธ์นั้นเป็นข้อผิดพลาดด้านข้อมูลประจำตัว

[backend/apps/accounts/application/use_cases/login_user.py · L27–33](../../../backend/apps/accounts/application/use_cases/login_user.py#L27-L33)

```python
email = EmailAddress(cmd.email)
user = self._user_repo.authenticate(email=email.value, raw_password=cmd.password)
if user is None:
    raise InvalidCredentialsError()

user.ensure_active()
tokens = self._token_service.issue_pair(user)
```

use case จะตรวจสอบสถานะ active ก่อนออกคู่โทเค็น การสมัครสมาชิกจะสร้างบัญชีบทบาทลูกค้า ส่วนการอนุมัติร้านค้าเป็นการเปลี่ยนบทบาทแยกต่างหาก

## ความล้มเหลวและการกู้คืน

โปรไฟล์ทดสอบใช้ตัวแฮชแบบเร็ว ดังนั้นเวลาตอบสนองในการทดสอบจึงไม่ได้สะท้อนประสิทธิภาพการเข้าสู่ระบบจริง คำขอเข้าสู่ระบบ การสมัครสมาชิก และการรีเซ็ตรหัสผ่านถูก [จำกัดอัตราตามที่อยู่ IP](../api/api-reference.md) ระบบไม่มีการล็อกบัญชีอัตโนมัติหรือการยืนยันตัวตนสองชั้น (2FA)

รหัสผ่านที่ลืมสามารถตั้งใหม่ได้ผ่านลิงก์ที่ใช้ได้ครั้งเดียวและหมดอายุภายในหนึ่งชั่วโมง คำตอบจากระบบจะเหมือนกันไม่ว่าอีเมลนั้นจะมีบัญชีอยู่หรือไม่ การเปลี่ยนรหัสผ่านจะออกจากระบบในทุกอุปกรณ์ บัญชีใหม่จะได้รับลิงก์สำหรับยืนยันอีเมลเช่นกัน แต่การสั่งซื้อไม่ได้ถูกบล็อกขณะที่ยังไม่ยืนยันอีเมล

ผู้ที่เข้าสู่ระบบอยู่เปลี่ยนรหัสผ่านได้ที่หน้าบัญชี (`/account`) ระบบจะถามรหัสผ่านปัจจุบัน เพื่อไม่ให้คนที่เจอโทรศัพท์ที่ไม่ได้ล็อกยึดบัญชีไปได้ อุปกรณ์อื่นจะถูกออกจากระบบ ส่วนเครื่องนี้ยังใช้งานต่อได้เพราะคำตอบมีโทเค็นชุดใหม่มาด้วย หากรหัสผ่านปัจจุบันไม่ถูกต้องจะตอบ `400` ไม่ใช่ `401` เพราะเบราว์เซอร์จะเข้าใจว่า `401` คือเซสชันหมดอายุ

เก็บข้อมูลบัญชีสาธิตไว้ใช้เฉพาะในเครื่องเท่านั้น

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/accounts tests/wave8/test_change_password.py` ผลลัพธ์ควรผ่านทั้งหมด ลองเปรียบเทียบกรณีที่ปฏิเสธการเข้าสู่ระบบกับกรณีการเรียก API ที่ยืนยันตัวตนแล้ว

ที่เกี่ยวข้อง · [ข้อผิดพลาด HTTP และการกู้คืน](../api/errors.md)

---

ก่อนหน้า · [ข้อผิดพลาด HTTP และการกู้คืน](../api/errors.md) · ถัดไป · [การเข้าสู่ระบบและการต่ออายุโทเค็น](../concept/session.md)
