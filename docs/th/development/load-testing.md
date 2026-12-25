# การทดสอบโหลดพร้อมกันและความเร็ว

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · การพัฒนา · [English](../../development/load-testing.md)

## เซิร์ฟเวอร์หนึ่งเครื่องรองรับผู้ซื้อและคำสั่งซื้อได้มากแค่ไหนก่อนจะเกิดข้อผิดพลาดหรือช้าลง?

การทดสอบระดับยูนิตและ concurrency ช่วยพิสูจน์ความถูกต้องสำหรับเธรดจำนวนไม่มาก แต่ไม่ได้วัดปริมาณงาน (throughput) หรือ tail latency ภายใต้ทราฟฟิกต่อเนื่อง ไฟล์ [deploy/speed_test.py](../../../deploy/speed_test.py) จะจำลองผู้ซื้อที่ใช้งานพร้อมกันไปยังชุดทดสอบบนเครื่องตัวเอง และรายงานจำนวนคำขอต่อวินาที ค่ามัธยฐาน (p50) และเปอร์เซ็นไทล์ที่ 95 (p95) ใน 3 รูปแบบการใช้งาน

```mermaid
flowchart TD
    A["ลงทะเบียนผู้ซื้อทดสอบ N คนบน localhost"] --> B["ระยะที่ 1: เปิดดูสินค้าพร้อมกัน (รายการ, รายละเอียด, ตัวกรอง)"]
    B --> C["ระยะที่ 2: สั่งซื้อ SKU ที่แตกต่างกัน"]
    C --> D["ระยะที่ 3: ทุกคนสั่งซื้อ SKU ยอดนิยมตัวเดียวกัน"]
    D --> E["รายงาน calls/s, p50, p95, คำสั่งซื้อที่ชำระแล้ว/นาที และข้อผิดพลาด"]
```

[deploy/speed_test.py · L161–167](../../../deploy/speed_test.py#L161-L167)

```python
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--url", default="http://localhost:8088")
parser.add_argument("--buyers", type=int, default=20)
parser.add_argument("--seconds", type=float, default=15)
options = parser.parse_args()
if urlsplit(options.url).hostname not in {"localhost", "127.0.0.1"}:
    sys.exit("This test creates buyers and orders, so it only runs against this computer.")
```

เนื่องจากสคริปต์นี้ลงทะเบียนผู้ซื้อจำลองและสร้างคำสั่งซื้อที่ชำระเงินจริง จึงปฏิเสธการทำงานกับโฮสต์อื่นที่ไม่ใช่ `localhost` หรือ `127.0.0.1`

[deploy/speed_test.py · L56–74](../../../deploy/speed_test.py#L56-L74)

```python
class OnePacketConnection(http.client.HTTPConnection):
    """Sends headers and body together, like a browser.

    Python sends them as two packets, and Docker Desktop then waits 40 ms between the two.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._unsent = b""

    def send(self, data: Any) -> None:
        self._unsent += data

    def getresponse(self) -> http.client.HTTPResponse:
        if self.sock is None:
            self.connect()
        unsent, self._unsent = self._unsent, b""
        self.sock.sendall(unsent)
        return super().getresponse()
```

ผู้เยี่ยมชมจำลองแต่ละคนจะเปิดการเชื่อมต่อ HTTP ค้างไว้หนึ่งเส้นและใช้ `OnePacketConnection` เพื่อส่ง header และ body พร้อมกันในการเรียก `sendall()` ครั้งเดียว เพื่อหลีกเลี่ยงอาการหน่วง 40 มิลลิวินาทีจาก delayed-ACK ระหว่างการส่งสองแพ็กเก็ตตามค่าเริ่มต้นของ Python กับ Docker Desktop ในช่วงทดสอบการสั่งซื้อ ระบบจะถือว่า HTTP `409` เป็นผลลัพธ์ปกติเมื่อสต็อกหมด แต่สถานะที่ไม่คาดคิดอื่น ๆ จะถูกนับเป็นข้อผิดพลาดและคืนค่า exit code `1`

## ความล้มเหลวและการกู้คืน

รันสคริปต์นี้เฉพาะกับชุดทดสอบแบบใช้แล้วทิ้งที่เติมข้อมูลเดโมไว้แล้วเท่านั้น (เช่น `compose.prod.yaml` ที่รับคำขอบน `http://localhost:8088` พร้อมตั้งค่า `ALLOW_SIMULATED_PAYMENTS=true`) ค่าที่วัดได้บนแล็ปท็อปสะท้อนถึง CPU ดิสก์ และภาระของ Docker Desktop บนเครื่องพัฒนา ไม่ใช่ความจุของฮาร์ดแวร์บน Production จริง

## วิธีตรวจสอบ

เมื่อสแต็กทดสอบแบบใช้แล้วทิ้งที่เติมข้อมูลไว้แล้วกำลังรันอยู่ที่ `http://localhost:8088` ให้รันคำสั่งนี้จากโฟลเดอร์รากของรีโพซิทอรี:

```powershell
python deploy/speed_test.py --url http://localhost:8088 --buyers 20 --seconds 15
```

ควรเห็นข้อผิดพลาดที่ไม่คาดคิดเป็น `0` และ exit code เป็น `0`

ที่เกี่ยวข้อง · [การทดสอบและเกณฑ์คุณภาพ](testing-and-quality-gates.md) · [คำขอจำนวนมากพร้อมกัน](../concept/concurrency.md)

---

ก่อนหน้า · [การทดสอบและเกณฑ์คุณภาพ](testing-and-quality-gates.md) · ถัดไป · [การเพิ่มฟีเจอร์ใหม่](adding-a-feature.md)
