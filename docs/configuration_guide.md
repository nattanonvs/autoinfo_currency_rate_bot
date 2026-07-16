# คู่มือการตั้งค่า

## วัตถุประสงค์

เอกสารนี้อธิบายการตั้งค่า `autoinfo_currency_rate_bot` หลังติดตั้งเสร็จ เพื่อให้ mini bar อัตราแลกเปลี่ยนและการอัปเดตข้อมูลจาก BOT ทำงานได้ถูกต้องในระบบ Odoo 15

โมดูลที่ใช้ต้องถูกวางไว้ใน path ที่ถูกต้องก่อนเสมอ:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## ตำแหน่งเมนูตั้งค่า

เข้าไปที่:

```text
Accounting > Configuration > Settings
```

จากนั้นมองหาบล็อกการตั้งค่าชื่อ `BOT Provider`

## ตัวเลือกที่ผู้ดูแลระบบต้องรู้

### `Enable Currency Rate Mini Bar`

- ชนิดข้อมูล: Boolean
- config parameter: `autoinfo_currency_rate_bot.enable_mini_bar`
- ค่าปริยาย: `True`
- หน้าที่: ใช้เปิดหรือปิด mini bar สำหรับทั้งระบบ
- ผลลัพธ์เมื่อปิด: ต่อให้ผู้ใช้มีสิทธิ์อยู่ใน group ที่เกี่ยวข้องก็จะไม่เห็น mini bar

### `Update Today Rates`

- หน้าที่: ใช้สั่งดึงอัตราแลกเปลี่ยนจาก BOT แบบบังคับสำหรับบริษัทปัจจุบัน
- เหมาะสำหรับ: ผู้ดูแลระบบหรือผู้รับผิดชอบงานบัญชีที่ต้องการ refresh ข้อมูลทันที
- ข้อควรระวัง: ควรใช้เมื่อมั่นใจว่าแหล่งข้อมูลภายนอกพร้อมใช้งานและ server ออกอินเทอร์เน็ตได้

### `Send Test Now`

- หน้าที่: ใช้ส่งอีเมลทดสอบทันทีจาก flow PDF ของ BOT
- จุดสำคัญ: ปุ่มนี้เป็นการส่งแบบ manual
- ผลลัพธ์: ระบบจะพยายามดึง PDF, parse ข้อมูล, สร้างเมล HTML และแนบ PDF ต้นฉบับ
- หมายเหตุ: ปุ่มนี้ไม่รอรอบ schedule ที่ตั้งไว้

## การตั้งค่าส่งเมลจาก PDF

### `BOT Source PDF URL`

- ใช้ระบุ URL ของไฟล์ PDF ต้นทาง
- ค่าเริ่มต้นควรเป็น URL ทางการของ BOT
- หากเปลี่ยน URL ควรทดสอบ `Send Test Now` ทันที

### `BOT Recipient Emails`

- ใช้ระบุรายชื่อผู้รับอีเมล
- คั่นได้ด้วย comma, semicolon หรือขึ้นบรรทัดใหม่
- ควรใส่อีเมลให้ครบก่อนเปิด schedule อัตโนมัติ

### `Use Default Important Currencies`

- ใช้ชุดค่าเริ่มต้น `USD`, `EUR`, `GBP`, `JPY`, `CNY`
- เหมาะสำหรับกรณีที่ยังไม่ต้องกำหนดรายการเอง

### `BOT Currency List Override`

- ใช้เมื่ออยากกำหนดรายการสกุลเงินเอง
- ตัวอย่าง:

```text
USD,EUR,JPY
```

## การตั้งเวลาอีเมล

หน้าตั้งค่าเดียวกันจะมีส่วน `Mail Schedule`

### `Mail Schedule Mode`

- `One Time` คือส่งครั้งเดียว
- `Repeat` คือส่งซ้ำตามรอบ

### `Mail Schedule Start At`

- ใช้กำหนดวันและเวลาเริ่มส่ง
- เป็นค่าหลักที่ระบบใช้ sync ไปยัง cron

### `Mail Schedule End At`

- ใช้กำหนดวันและเวลาหยุดส่ง
- ถ้าเว้นว่าง ระบบจะทำงานต่อไปตามรอบที่ตั้งไว้
- ถ้าเลยเวลานี้แล้ว cron จะถูกปิดอัตโนมัติ

### `Mail Repeat Every`

- จำนวนรอบที่ใช้ส่งซ้ำ เช่น `1`, `2`, `4`

### `Mail Repeat Unit`

- หน่วยเวลาที่ใช้ส่งซ้ำ
- ใช้ได้กับ `Day`, `Week`, `Month`

### `Mail Repeat Weekday`

- ใช้เฉพาะกรณีเลือก `Week`
- ใช้กำหนดวันในสัปดาห์ที่ต้องการส่ง

## พารามิเตอร์เชิงเทคนิค

### `autoinfo_currency_rate_bot.enable_mini_bar`

- ประเภท: Boolean
- จุดประสงค์: ควบคุมการแสดง mini bar ทั้งระบบ
- ผลกระทบเมื่อเปลี่ยนค่า:
  - `True` ผู้ใช้ที่มีสิทธิ์จะเห็น mini bar
  - `False` ผู้ใช้ทุกคนจะไม่เห็น mini bar

### `autoinfo_currency_rate_bot.public_xls_url`

- ประเภท: String
- ค่าเริ่มต้น: `https://www.thaifxrates.net/ER_XLS_EN.xls`
- จุดประสงค์: ระบุ URL ของไฟล์สาธารณะที่โมดูลใช้ parse อัตราแลกเปลี่ยนจาก BOT
- คำแนะนำ: อย่าเปลี่ยนค่านี้หากยังไม่มีเหตุผลด้านโครงสร้างข้อมูลหรือแหล่งข้อมูลเปลี่ยนจริง

### `autoinfo_currency_rate_bot.mail_schedule_mode`

- ประเภท: Selection
- ค่าใช้งาน: `one_time`, `repeat`
- จุดประสงค์: กำหนดโหมดตั้งเวลาเมล

### `autoinfo_currency_rate_bot.mail_schedule_start_at`

- ประเภท: Datetime
- จุดประสงค์: กำหนดวันและเวลาเริ่มต้นของ schedule

### `autoinfo_currency_rate_bot.mail_schedule_end_at`

- ประเภท: Datetime
- จุดประสงค์: กำหนดวันและเวลาหยุดส่ง

### `autoinfo_currency_rate_bot.mail_repeat_every`

- ประเภท: Integer
- จุดประสงค์: จำนวนรอบของการส่งซ้ำ

### `autoinfo_currency_rate_bot.mail_repeat_unit`

- ประเภท: Selection
- ค่าใช้งาน: `days`, `weeks`, `months`
- จุดประสงค์: หน่วยเวลาของการส่งซ้ำ

### `autoinfo_currency_rate_bot.mail_repeat_weekday`

- ประเภท: Selection
- ค่าใช้งาน: `0` ถึง `6`
- จุดประสงค์: วันในสัปดาห์ที่ใช้เมื่อเลือกส่งซ้ำแบบรายสัปดาห์

## การกำหนดสิทธิ์ผู้ใช้

- ชื่อ group: `Can View Currency Rate Bar`
- XML ID: `autoinfo_currency_rate_bot.group_currency_rate_bar_viewer`
- แนวทางใช้งาน:
  - กำหนดเฉพาะผู้ใช้ที่ต้องเห็น mini bar
  - กำหนดเฉพาะผู้ใช้ที่มีหน้าที่ refresh หรืออ้างอิงข้อมูลอัตราในงานประจำ
  - ไม่ควรเปิดให้ทุกคนโดยไม่จำเป็น

## การทำงานของ scheduler

- ชื่อ scheduled action: `BOT Currency Rates Update`
- พฤติกรรมหลัก:
  - อัปเดตข้อมูลอัตราแลกเปลี่ยนตามรอบเวลาของระบบ
  - ใช้นโยบายเวลา `18:00` กรุงเทพฯ สำหรับการพิจารณาอัตราของวันปัจจุบัน
  - หากผู้ใช้ต้องการอัปเดตก่อนรอบ สามารถใช้การ refresh แบบ manual ตามสิทธิ์ที่กำหนด

## การทำงานของ mail schedule

- ชื่อ scheduled action ของการส่งเมล: `BOT Weekly Exchange Rate Mail`
- ระบบใช้ cron ตัวเดิมเพียงตัวเดียว แล้ว sync ค่าจากหน้า Settings เมื่อกด `Save`
- ถ้าเลือก `One Time` ระบบจะตั้ง cron ให้รันครั้งเดียว
- ถ้าเลือก `Repeat` ระบบจะตั้งรอบตาม `Repeat Every` และ `Repeat Unit`
- ถ้าเลือก `Week` ระบบจะใช้ `Mail Repeat Weekday`
- ถ้าเลย `Mail Schedule End At` แล้ว cron จะถูกปิดอัตโนมัติ

## คำแนะนำในการตั้งค่าใช้งานจริง

1. ติดตั้ง dependency ให้ครบก่อน
2. ตรวจสอบว่า Odoo โหลดโมดูลจาก `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot` ได้จริง
3. เริ่มจากปิด mini bar ชั่วคราวใน environment ใหม่
4. ทดสอบกับผู้ใช้ตัวอย่างที่อยู่ใน group `Can View Currency Rate Bar`
5. เมื่อตรวจสอบพฤติกรรมถูกต้องแล้วจึงเปิดใช้กับผู้ใช้จริง

## แนวปฏิบัติที่แนะนำ

- ใช้ mini bar เป็นข้อมูลช่วยตัดสินใจ ไม่ใช่ตัวแทนการตรวจสอบทางบัญชี
- จำกัดสิทธิ์ refresh ให้กับทีมบัญชีหรือทีม operation ที่เกี่ยวข้อง
- ตรวจสอบ URL ของ BOT เฉพาะเมื่อรูปแบบแหล่งข้อมูลภายนอกเปลี่ยน
- หากพบปัญหาระหว่างใช้งาน ให้ปิด mini bar ชั่วคราวผ่าน setting ส่วนกลางก่อนวิเคราะห์เชิงลึก
