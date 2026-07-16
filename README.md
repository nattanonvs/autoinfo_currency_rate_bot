# AUTO-INFO : Currency Rate Bot

## โมดูลนี้คืออะไร

โมดูล `autoinfo_currency_rate_bot` ใช้กับ Odoo 15 และช่วยงาน 3 ส่วนหลัก

1. อัปเดตอัตราแลกเปลี่ยนจาก BOT เข้าระบบ
2. แสดง mini bar ของอัตราแลกเปลี่ยนบนเอกสารที่รองรับ
3. ส่งอีเมลสรุปอัตราแลกเปลี่ยนแบบ HTML จากข้อมูลที่อ่านจากไฟล์ PDF ทางการ พร้อมแนบไฟล์ PDF ต้นฉบับ

## ขอบเขตงาน

- ใช้กับ Odoo `15.0`
- เป็นโมดูลแบบ `EXTENDED`
- ใช้กับโมดูลเดียวคือ `autoinfo_currency_rate_bot`

## ความสามารถของโมดูล

- อัปเดตอัตราแลกเปลี่ยนจาก BOT
- ใช้นโยบาย cutoff เวลา `18:00` ของกรุงเทพฯ สำหรับการคำนวณวันของ mini bar
- แสดง mini bar ใน `account.move`, `account.payment`, `sale.order`, และ `purchase.order`
- รองรับปุ่ม `Update Today Rates` สำหรับบังคับอัปเดตเรททันที
- รองรับปุ่ม `Send Test Now` และ cron `BOT Weekly Exchange Rate Mail` สำหรับ flow อีเมลรายสัปดาห์
- flow อีเมลปัจจุบันเป็น `PDF HTML mail flow`
  - ดาวน์โหลดไฟล์จาก `BOT Source PDF URL`
  - อ่านข้อความจาก PDF ด้วย `pypdf` หรือ `PyPDF2`
  - parse ตารางค่าเงินที่เลือก
  - สร้างอีเมล HTML พร้อมตารางสรุป
  - แนบไฟล์ PDF ต้นฉบับไปกับอีเมล
- มี `PNG capture flow` แยกต่างหากในชั้น service สำหรับการจับภาพหน้าเว็บด้วย Playwright แต่ flow ส่งอีเมลที่เรียกจากหน้า Settings ปัจจุบันไม่ได้ใช้เส้นทางนี้

## สิ่งที่ต้องมี

- `account`
- `sale`
- `purchase`
- `dtr_exchange_rate`
- `dtr_sales_exchange_rate`
- `dtr_purchase_exchange_rate`
- Python package `requests`
- Python package `pypdf` หรือ `PyPDF2` สำหรับ `PDF HTML mail flow`
- Python package `playwright` และ browser binaries เฉพาะกรณีใช้งาน `PNG capture flow`

## การตั้งค่าที่เกี่ยวกับ BOT PDF HTML mail flow

ตั้งค่าที่ `Accounting > Configuration > Settings` ในกล่อง `BOT Provider`

- `BOT Source PDF URL`: URL ของไฟล์ PDF ต้นทาง
- `BOT Recipient Emails`: รายชื่อผู้รับอีเมล คั่นด้วย comma, semicolon หรือขึ้นบรรทัดใหม่
- `Use Default Important Currencies`: ใช้ชุดค่าเริ่มต้น `USD`, `EUR`, `GBP`, `JPY`, `CNY`
- `BOT Currency List Override`: override รายการค่าเงินที่ต้องการส่งจริง
- `Last Fetch At`, `Last Capture At`, `Last Send At`, `Last Error`: สถานะล่าสุดของ flow

ฟิลด์ต่อไปนี้ยังมีอยู่ในหน้า Settings แต่ใช้กับ `PNG capture flow` ไม่ใช่ `PDF HTML mail flow`

- `BOT Capture Page URL`
- `BOT Capture Selector`
- `BOT Chromium Executable Path`
- `BOT Capture Timeout (seconds)`

## path ติดตั้งหลัก

โฟลเดอร์โมดูลที่ใช้จริงบน Linux ให้ใช้ path นี้:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## วิธีติดตั้งแบบสั้น

1. วางโฟลเดอร์โมดูลไว้ใน addons path
2. ตรวจ dependency ของ Odoo และ Python packages ให้ครบ
3. รีสตาร์ต Odoo
4. กดอัปเดตรายการ Apps
5. ค้นหา `AUTO-INFO : Currency Rate Bot`
6. กดติดตั้ง

## เอกสารประกอบ

- [คู่มือติดตั้ง](docs/installation_guide.md)
- [คู่มือการตั้งค่า](docs/configuration_guide.md)
- [คู่มือผู้ใช้](docs/user_guide.md)
- [คู่มือการใช้งาน](docs/usage_guide.md)
- [คู่มือเทคนิค](docs/technical_guide.md)
- [คู่มือการอัปเดต](docs/update_guide.md)
- [คู่มือการถอนติดตั้ง](docs/uninstallation_guide.md)
- [วิธีแก้ปัญหา](docs/troubleshooting.md)

## ผู้ดูแล

- Original Owner: The Auto-Info Co., Ltd.
- Current Owner: The Auto-Info Co., Ltd.

## Credits

Development Team: The Auto-Info Co., Ltd. : Dev Team / Mr. Nattanon Vinyangkoon - Project conception, implementation, and thorough review of all deliverables.

AI Coding Assistant: TRAE SOLO / MICROSOFT 365 COPILOT - Utilized to support code generation and productivity improvements under human oversight.

## Changelog Summary

### 2026-07-10

- Documentation updates
  - ปรับ README ให้ระบุชัดว่า flow ส่งอีเมลปัจจุบันเป็น `PDF HTML mail flow`
  - แยกขอบเขตของ `PDF HTML mail flow` ออกจาก `PNG capture flow`
  - เพิ่มรายละเอียดค่าตั้งค่า, dependency และสถานะที่เกี่ยวกับการส่งอีเมลจาก PDF

### 2026-07-11

- Bug fixes
  - ทำ `ir_cron.xml` เป็น `noupdate` เพื่อไม่ให้ schedule ที่ผู้ใช้ตั้งจากหน้า Settings ถูกรีเซ็ตตอน upgrade โมดูล
- Feature adjustments
  - เพิ่มการตั้งเวลา `ส่งเมล` แบบ `ครั้งเดียว` และ `ทำซ้ำ` จากหน้า Settings
  - รองรับ `Start At`, `End At`, `Repeat Every`, `Repeat Unit`, และ `Weekday`
- Structure/documentation updates
  - ปรับ logo ใหม่ใน `static/description/icon.svg`
  - เพิ่ม/ปรับเอกสารติดตั้ง, ตั้งค่า, ใช้งาน, อัปเดต, ถอนติดตั้ง, เทคนิค, และแก้ปัญหา
  - ย้ำ path ติดตั้งหลักเป็น `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`

### 2026-06-30

- Bug fixes
  - ปรับค่าเริ่มต้น URL และ selector สำหรับหน้าอัตราแลกเปลี่ยนใหม่ของ BOT
  - ปรับข้อความในหน้า Settings ให้ตรงกับการทำงานจริงว่าใช้ร่วมกันทั้งฐานข้อมูล
  - ปรับ cron ส่งอีเมลรายสัปดาห์ให้ไม่ใช้วันที่คงที่
- Feature adjustments
  - เพิ่มการกดคุกกี้อัตโนมัติแบบ best-effort ก่อนจับภาพ
  - เพิ่ม Playwright capture flow สำหรับจับภาพ element ตาม selector
- Refactoring
  - ปรับเอกสารให้ตรงกับโค้ดจริงและขอบเขตโมดูลปัจจุบัน
- Structure/documentation updates
  - เพิ่ม `docs/user_guide.md`
  - เพิ่ม `docs/technical_guide.md`
  - ปรับ `docs/troubleshooting.md`
