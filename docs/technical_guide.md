# คู่มือเทคนิค

## การติดตั้ง

1. วางโฟลเดอร์ `autoinfo_currency_rate_bot` ไว้ใน addons path
2. ตรวจว่า dependency ต่อไปนี้มีอยู่จริง
   - `account`
   - `sale`
   - `purchase`
   - `dtr_exchange_rate`
   - `dtr_sales_exchange_rate`
   - `dtr_purchase_exchange_rate`
3. ถ้าจะใช้ `BOT PDF HTML mail flow` ให้ติดตั้ง PDF backend อย่างน้อยหนึ่งตัว

```bash
python3 -m pip install pypdf
```

หรือ

```bash
python3 -m pip install PyPDF2
```

4. ถ้าจะใช้ `PNG capture flow` เพิ่มเติม ให้ติดตั้ง Playwright

ตัวอย่างคำสั่ง

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
```

ถ้าเป็น Ubuntu ให้ตรวจ path ของ browser ด้วย เช่น

```bash
which chromium
which chromium-browser
which google-chrome
ls -l /snap/bin/chromium
```

5. รีสตาร์ต Odoo
6. อัปเดตรายการ Apps
7. ติดตั้งโมดูล

## วิธีอัปเดต

1. สำรองฐานข้อมูลก่อน
2. วางไฟล์เวอร์ชันใหม่ทับของเดิม
3. รีสตาร์ต Odoo
4. อัปเกรดโมดูล

ตัวอย่างคำสั่ง

```bash
python3 odoo-bin -c /etc/odoo/odoo.conf -d <database> -u autoinfo_currency_rate_bot --stop-after-init
```

## วิธีถอนติดตั้ง

1. สำรองฐานข้อมูลก่อน
2. เข้า Odoo ด้วยสิทธิ์ผู้ดูแล
3. ไปที่ `Apps`
4. ค้นหา `AUTO-INFO : Currency Rate Bot`
5. กด `Uninstall`

## หมายเหตุทางเทคนิค

- ค่าในหน้า Settings ใช้ร่วมกันทั้งฐานข้อมูล
- mini bar ใช้กับ `account.move`, `account.payment`, `sale.order`, `purchase.order`
- มี cron 2 ตัว
  - อัปเดตเรทรายชั่วโมง
  - ส่งอีเมลสรุปอัตราแลกเปลี่ยนจากไฟล์ PDF ทางการ โดยใช้ cron ตัวเดียวและ sync ค่าจาก Settings
- ปุ่ม `Send Test Now` และ cron `BOT Weekly Exchange Rate Mail` เรียก `res.config.settings.cron_send_weekly_rate_email()` และต่อไปที่ `autoinfo.currency.rate.mailer.send_weekly_rate_email()`
- `PDF HTML mail flow` ทำงานตามลำดับดังนี้
  - อ่านค่า `BOT Source PDF URL`, `BOT Recipient Emails`, `Use Default Important Currencies`, `BOT Currency List Override`
  - ดาวน์โหลด PDF ด้วย `requests.get(..., timeout=60)`
  - อ่านข้อความจาก PDF โดยลอง backend ตามลำดับนี้
  - `pypdf`
  - `PyPDF2`
  - parse ข้อความด้วย regex เพื่อหา `rate_date`, `currency_code`, `buying_sight_bill`, `buying_transfer`, `average_selling_rate`
  - กรองเฉพาะรายการสกุลเงินที่ถูกเลือก
  - สร้าง `mail.mail` ที่มี HTML table ใน `body_html`
  - แนบ PDF ต้นฉบับเป็น `application/pdf`
- `PDF HTML mail flow` ไม่ต้องใช้ Playwright
- ถ้าไม่มีไลบรารีที่รองรับอยู่ใน environment ระบบจะ fail แบบชัดเจนและเก็บข้อความไว้ใน `Last Error`
- ถ้าเปิดไฟล์ PDF ได้แต่ดึงข้อความที่ใช้งานไม่ได้ ระบบจะ fail แบบชัดเจนและเก็บข้อความไว้ใน `Last Error`
- ถ้า parse แล้วไม่พบสกุลเงินตามที่เลือก ระบบจะ raise `No selected currencies were found in the official source.`
- เมื่อส่งสำเร็จ ระบบจะอัปเดต `Last Fetch At`, `Last Capture At`, `Last Send At` และล้าง `Last Error`
- `Last Capture At` ถูกใช้เป็น status timestamp ของ flow นี้ แม้จะไม่ได้มีการ capture หน้าเว็บจริง
- การจับภาพใช้ `playwright.sync_api` เฉพาะ `PNG capture flow`
- ฟิลด์ `BOT Chromium Executable Path` จะ map ไปที่ `ir.config_parameter`
  - key: `autoinfo_currency_rate_bot.capture_chromium_executable_path`
- ถ้าผู้ใช้กรอก path มาและไฟล์นั้นมีอยู่จริงพร้อม execute permission ระบบจะส่งค่า `executable_path` ให้ Playwright
- ถ้า field นี้ว่างหรือ path ที่กรอกใช้ไม่ได้ ระบบจะ fallback ไปลอง path มาตรฐานตามลำดับ
  - `/usr/bin/chromium`
  - `/usr/bin/chromium-browser`
  - `/snap/bin/chromium`
  - `/usr/bin/google-chrome`
- ถ้าจับภาพไม่ได้ ระบบจะเก็บข้อความไว้ใน `Last Error`

## Mail Schedule Flow

- ระบบใช้ cron ส่งเมลตัวเดิมคือ `BOT Weekly Exchange Rate Mail` เพียงตัวเดียว
- เมื่อกด Save ที่หน้า Settings ระบบจะ validate ค่า schedule ก่อน
- จากนั้นระบบจะเขียนค่าลง `ir.config_parameter`
- หลังจากบันทึกแล้ว ระบบจะคำนวณ `nextcall`, `interval_number`, `interval_type`, `numbercall` และอัปเดต `ir_cron_bot_weekly_rate_mail`
- ถ้า `Mail Schedule Mode` เป็น `One Time` cron จะถูกตั้งให้รันครั้งเดียวด้วย `numbercall = 1`
- ถ้า `Mail Schedule Mode` เป็น `Repeat` cron จะถูกตั้งให้รันซ้ำตาม `Mail Repeat Every` และ `Mail Repeat Unit`
- ถ้า repeat unit เป็น `weeks` ระบบจะเลื่อน `nextcall` ให้ตรงกับ `Mail Repeat Weekday`
- เมื่อ cron ทำงาน ถ้าเวลาปัจจุบันเกิน `Mail Schedule End At` ระบบจะปิด cron อัตโนมัติ
- ปุ่ม `Send Test Now` ไม่ได้ block ตาม schedule เพราะตั้งใจให้ใช้เป็น manual-send path สำหรับทดสอบ

## Mapping ของค่าตั้งค่า

- `BOT Source PDF URL` -> `autoinfo_currency_rate_bot.source_pdf_url`
- `BOT Capture Page URL` -> `autoinfo_currency_rate_bot.capture_page_url`
- `BOT Capture Selector` -> `autoinfo_currency_rate_bot.capture_selector`
- `BOT Chromium Executable Path` -> `autoinfo_currency_rate_bot.capture_chromium_executable_path`
- `BOT Capture Timeout (seconds)` -> `autoinfo_currency_rate_bot.capture_timeout_seconds`
- `BOT Recipient Emails` -> `autoinfo_currency_rate_bot.recipient_emails`
- `Mail Schedule Mode` -> `autoinfo_currency_rate_bot.mail_schedule_mode`
- `Mail Schedule Start At` -> `autoinfo_currency_rate_bot.mail_schedule_start_at`
- `Mail Schedule End At` -> `autoinfo_currency_rate_bot.mail_schedule_end_at`
- `Mail Repeat Every` -> `autoinfo_currency_rate_bot.mail_repeat_every`
- `Mail Repeat Unit` -> `autoinfo_currency_rate_bot.mail_repeat_unit`
- `Mail Repeat Weekday` -> `autoinfo_currency_rate_bot.mail_repeat_weekday`
- `Use Default Important Currencies` -> `autoinfo_currency_rate_bot.use_default_important_currencies`
- `BOT Currency List Override` -> `autoinfo_currency_rate_bot.currency_list_override`
- `Last Fetch At` -> `autoinfo_currency_rate_bot.last_fetch_at`
- `Last Capture At` -> `autoinfo_currency_rate_bot.last_capture_at`
- `Last Send At` -> `autoinfo_currency_rate_bot.last_send_at`
- `Last Error` -> `autoinfo_currency_rate_bot.last_error`

## รายละเอียดการเลือกสกุลเงิน

- ถ้า `BOT Currency List Override` มีค่า ระบบจะใช้ค่าจากช่องนี้ก่อนเสมอ
- ถ้า `BOT Currency List Override` ว่างและ `Use Default Important Currencies` เป็นจริง ระบบจะใช้ `USD`, `EUR`, `GBP`, `JPY`, `CNY`
- ถ้าทั้งสองทางไม่ให้รายการสกุลเงิน ระบบจะได้รายการว่าง และ downstream parsing จะไม่กรองตาม currency code

## ข้อจำกัดของ PDF parser

- parser อาศัยรูปแบบข้อความที่ได้จาก PDF ภาษาอังกฤษแนวเดียวกับ `ER_PDF_EN.pdf`
- regex ปัจจุบันรองรับแถวที่มี 3 ตัวเลขท้ายบรรทัด คือ `buying_sight_bill`, `buying_transfer`, `average_selling_rate`
- ระบบดึง `unit` จากข้อความในวงเล็บ เช่น `JAPAN (100 Yen)`
- ถ้า BOT หรือแหล่ง PDF เปลี่ยน layout มาก อาจดาวน์โหลดไฟล์ได้แต่ parse ไม่ผ่าน

## หมายเหตุเฉพาะ Ubuntu

- Ubuntu บางเครื่องติดตั้ง Chromium ผ่าน apt จะได้ path เป็น `/usr/bin/chromium-browser`
- Ubuntu บางเครื่องติดตั้ง Chromium ผ่าน Snap จะได้ path เป็น `/snap/bin/chromium`
- ถ้าใช้ Google Chrome ให้ใส่ `/usr/bin/google-chrome`
- แนะนำให้กรอก `BOT Chromium Executable Path` ชัดเจนเมื่อรัน Odoo เป็น service เพื่อเลี่ยงปัญหา PATH environment ไม่ตรงกับ shell
- สามารถตรวจสิทธิ์ execute ได้ด้วยคำสั่ง

```bash
test -x /usr/bin/chromium && echo OK
test -x /usr/bin/chromium-browser && echo OK
test -x /snap/bin/chromium && echo OK
test -x /usr/bin/google-chrome && echo OK
```

## โครงสร้างหลักของโมดูล

- `models/`
  - logic หลักของเรท, mini bar, settings, PDF mail flow และ PNG capture flow
- `views/`
  - หน้า settings และ view inheritance ของ mini bar
- `security/`
  - กลุ่มผู้ใช้สำหรับดู mini bar
- `data/`
  - ค่าเริ่มต้นและ cron
- `docs/`
  - เอกสารประกอบ
- `tests/`
  - smoke tests และ mailer tests

## หมายเหตุเรื่อง dependency

- ถ้าไม่มี DTR exchange rate modules โมดูลนี้จะติดตั้งไม่ได้
- ถ้าไม่มี `pypdf` และ `PyPDF2` ทั้งคู่ ส่วน `BOT PDF HTML mail flow` จะใช้งานไม่ได้
- ถ้าไม่มี Playwright ส่วน `PNG capture flow` จะใช้งานไม่ได้
- โมดูลนี้ไม่แก้ Odoo core
