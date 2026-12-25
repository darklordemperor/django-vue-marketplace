# การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/backups.md)

## เราจะรู้ได้อย่างไรว่าไฟล์สำรองฐานข้อมูลสามารถกู้คืนได้จริงก่อนถึงเวลาจำเป็น?

ไฟล์สำรองที่ไม่เคยผ่านการทดสอบกู้คืนอาจเสียหายแบบเงียบ ๆ และใช้งานไม่ได้เมื่อเกิดเหตุขัดข้องจริง สแต็ก Production จึงรันคอนเทนเนอร์ `backup` แยกต่างหากเพื่อสร้างไฟล์สำรอง PostgreSQL แบบ custom-format ทุกวัน และพิสูจน์ไฟล์แต่ละชุดทันทีด้วยการกู้คืนลงฐานข้อมูลชั่วคราวก่อนจะถือว่าเสร็จสมบูรณ์

[![เวิร์กโฟลว์การสำรองข้อมูลที่ผ่านการตรวจสอบรายวันและการกู้คืนแบบ Atomic ที่ปลอดภัย](../../infrastructure/verified-backup-restore.jpg)](../../infrastructure/verified-backup-restore.jpg)

```mermaid
flowchart TD
    A["pg_dump --format=custom ลงไฟล์ .part"] --> B["กู้คืนลงฐานข้อมูลชั่วคราว (scratch DB)"]
    B --> C["ตรวจสอบจำนวน django_migrations > 0"]
    C --> D["ลบฐานข้อมูลชั่วคราวและคัดลอก /media"]
    D --> E["เปลี่ยนชื่อไฟล์แบบ Atomic จาก .part เป็น .dump"]
    E --> F["ลบไฟล์สำรองที่เก่ากว่า BACKUP_KEEP_DAYS"]
```

[deploy/backup.sh · L23–36](../../../deploy/backup.sh#L23-L36)

```sh
back_up() {
  name="$PGDATABASE-$(date -u +%Y%m%d-%H%M%S).dump"
  rm -f "$DIR"/*.part
  pg_dump --format=custom --file "$DIR/$name.part"
  load "$DIR/$name.part" "$SCRATCH"
  sql "DROP DATABASE \"$SCRATCH\" WITH (FORCE)"
  # Images only get added here. One deleted from the shop stays in the backup.
  mkdir -p "$DIR/media"
  cp -ru /media/. "$DIR/media/"
  # The final name appears only when everything above worked
  mv "$DIR/$name.part" "$DIR/$name"
  find "$DIR" -maxdepth 1 -name '*.dump' -mtime "+${BACKUP_KEEP_DAYS:-14}" -delete
  log "saved and restored $name ($(du -h "$DIR/$name" | cut -f1))"
}
```

สคริปต์จะเขียนลงไฟล์ `.part` ก่อน แล้วกู้คืนลงใน `${PGDATABASE}_restore_test` ตรวจสอบว่าตาราง `django_migrations` มีข้อมูล จากนั้นคัดลอกรูปภาพสินค้าที่อัปโหลดจาก `/media` ไปยัง `/backups/media` แล้วจึงเปลี่ยนชื่อ `.part` เป็น `.dump` ตัว healthcheck ของ Compose จะรายงานว่าล้มเหลวหากไม่มีไฟล์ `.dump` ที่สร้างสำเร็จภายใน 26 ชั่วโมงล่าสุด (`-mmin -1560`)

[deploy/backup.sh · L38–56](../../../deploy/backup.sh#L38-L56)

```sh
restore() {
  file="$DIR/$(basename "$1")"
  [ -f "$file" ] || { log "no such backup: $1"; ls "$DIR"; exit 1; }
  if [ "$(sql "SELECT count(*) FROM pg_stat_activity WHERE datname = '$PGDATABASE'")" != 0 ]; then
    log "the shop is still using the database. Stop backend, live, worker and beat first."
    exit 1
  fi
  kept="${PGDATABASE}_before_$(date -u +%Y%m%d_%H%M%S)"
  load "$file" "${PGDATABASE}_new"
  # Both renames or neither, so there is always a database with the right name
  psql -qX -v ON_ERROR_STOP=1 --single-transaction -d postgres \
    -c "ALTER DATABASE \"$PGDATABASE\" RENAME TO \"$kept\"" \
    -c "ALTER DATABASE \"${PGDATABASE}_new\" RENAME TO \"$PGDATABASE\""
  cp -ru "$DIR/media/." /media/
  # The folder belongs to the shop's own user, and so must every image in it
  chown -R "$(stat -c %u:%g /media)" /media
  chmod -R u=rwX,go=rX /media
  log "restored $(basename "$file"). The old database is kept as $kept"
}
```

การกู้คืนจะปฏิเสธการทำงานหาก `backend`, `worker` หรือ `beat` ยังคงเปิดการเชื่อมต่อค้างไว้ โดยจะโหลดไฟล์สำรองที่เลือกลงใน `${PGDATABASE}_new` แล้วสลับชื่อด้วยคำสั่ง `ALTER DATABASE ... RENAME` ภายในธุรกรรมเดียว ทำให้ฐานข้อมูลหลักไม่เคยหายไป และยังคงเก็บฐานข้อมูลก่อนกู้คืนไว้ในชื่อ `${PGDATABASE}_before_<timestamp>`

## ความล้มเหลวและการกู้คืน

ไฟล์สำรองจะถูกเก็บบนเครื่องโฮสต์ภายใต้ `BACKUP_DIR` (ค่าเริ่มต้นคือ `./backups` เก็บไว้ `BACKUP_KEEP_DAYS=14` วัน) การคัดลอกโฟลเดอร์นี้ออกไปยังเครื่องอื่นหรือ object store ยังคงเป็นหน้าที่ของผู้ดูแลระบบ เพราะหากดิสก์บนเครื่องเสียหายหรือสูญหาย จะเสียทั้ง volume ข้อมูลจริงและ `./backups` ไปพร้อมกัน และเนื่องจากเป็นการสำรองข้อมูลแบบ logical dump รายวัน ไม่ใช่การเก็บ WAL ต่อเนื่อง จึงไม่สามารถกู้คืนย้อนหลังแบบระบุเวลา (point-in-time recovery) ระหว่างวันได้

## วิธีตรวจสอบ

งาน `production` ใน [ci.yml](../../../.github/workflows/ci.yml#L127-L140) จะรันการซ้อมสำรองและกู้คืนแบบครบวงจรในทุกบิลด์ของ CI โดยสร้างไฟล์มาร์กเกอร์ใน `media/` สั่ง `backup.sh now` เพิ่มตารางจำลองและลบไฟล์มาร์กเกอร์ออก จากนั้นหยุดเซอร์วิสแอป รัน `backup.sh restore` สตาร์ตสแต็กใหม่ และยืนยันว่าไฟล์มาร์กเกอร์กลับมาส่วนตารางที่สร้างหลังการสำรองหายไป

ที่เกี่ยวข้อง · [การรันบน Production ด้วย Docker](production.md) · [สคีมาฐานข้อมูล PostgreSQL](postgresql.md)

---

ก่อนหน้า · [การรันบน Production ด้วย Docker](production.md) · ถัดไป · [สคีมาฐานข้อมูล PostgreSQL](postgresql.md)
