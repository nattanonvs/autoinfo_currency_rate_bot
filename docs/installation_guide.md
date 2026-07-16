# คู่มือติดตั้ง

<p style="color: red;"><strong>คำเตือนสำคัญ:</strong> ก่อนติดตั้งโมดูลนี้ต้องวางโฟลเดอร์โมดูลไว้ที่ <code>/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot</code> หรือใน addons path ที่เทียบเท่ากันเท่านั้น และต้องมี dependency ที่เกี่ยวข้องครบทุกตัว หากติดตั้งโดย path ไม่ถูกต้องหรือ dependency ไม่ครบ ระบบอาจไม่พบโมดูลหรือโหลดมุมมองที่เกี่ยวข้องไม่สมบูรณ์</p>

## วัตถุประสงค์

เอกสารนี้อธิบายขั้นตอนติดตั้ง `autoinfo_currency_rate_bot` บน Odoo 15 อย่างละเอียด ตั้งแต่การเตรียม environment การวางไฟล์โมดูล การอัปเดตรายการแอป ไปจนถึงการตรวจสอบหลังติดตั้ง

## path ติดตั้งที่ต้องใช้

path เป้าหมายบน Linux ที่ต้องระบุให้ชัดเจนคือ:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

หากเป็นเครื่องพัฒนาหรือเครื่องแพ็กบน Windows สามารถอ้างอิง path ตัวอย่างดังนี้:

```text
c:\odoo\addons_custom\autoinfo_currency_rate_bot
```

## สิ่งที่ต้องมีก่อนเริ่ม

- Odoo เวอร์ชัน `15.0`
- สิทธิ์เข้าถึง PostgreSQL ของฐานข้อมูลเป้าหมาย
- addons path ที่ชี้มาถึง `/var/odoo/custom15_autoinfo`
- dependency ที่ติดตั้งได้และมองเห็นจากระบบ ได้แก่:
  - `dtr_exchange_rate`
  - `dtr_sales_exchange_rate`
  - `dtr_purchase_exchange_rate`
- โมดูลพื้นฐานที่เกี่ยวข้องพร้อมใช้งาน ได้แก่:
  - `account`
  - `sale`
  - `purchase`

## ขั้นตอนวางไฟล์โมดูล

1. คัดลอกโฟลเดอร์ `autoinfo_currency_rate_bot` ไปไว้ที่:
   - `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
2. ตรวจสอบสิทธิ์ไฟล์ให้ Odoo service สามารถอ่านได้
3. ตรวจสอบว่าไฟล์ `__manifest__.py` อยู่ในโฟลเดอร์โมดูลปลายทางจริง
4. ตรวจสอบว่า Odoo config มี `addons_path` ที่รวม `/var/odoo/custom15_autoinfo` อยู่แล้ว

## ตัวอย่างการตั้งค่า addons_path

ตัวอย่างแนวคิดในไฟล์ config:

```text
addons_path = /var/odoo/odoo15/addons,/var/odoo/custom15_autoinfo
```

หมายเหตุ: ค่า path จริงในระบบของแต่ละเครื่องอาจต่างกัน แต่ต้องมี `/var/odoo/custom15_autoinfo` อยู่ในรายการ

## ขั้นตอนติดตั้งจากหน้า Apps

1. restart service ของ Odoo หรือ reload process หลังคัดลอกไฟล์เสร็จ
2. เข้าระบบด้วยผู้ใช้ที่มีสิทธิ์ผู้ดูแล
3. เปิดเมนู `Apps`
4. กดอัปเดตรายการแอปถ้าระบบยังไม่เห็นโมดูล
5. ค้นหาคำว่า `AUTO-INFO : Currency Rate Bot`
6. กด `Install`

## ตัวอย่างติดตั้งด้วยคำสั่ง

```bash
python odoo-bin -c /etc/odoo/odoo.conf -d <clean_db> -i autoinfo_currency_rate_bot --without-demo=all --stop-after-init
```

กรณีใช้งานจริงบน Linux ให้ยืนยันก่อนว่าคำสั่งข้างต้นรันกับ environment ที่มองเห็น path นี้:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## สิ่งที่ควรตรวจสอบหลังติดตั้ง

หลังติดตั้งสำเร็จ ให้ตรวจสอบรายการต่อไปนี้:

- หน้า `Settings` มีบล็อก `BOT Provider`
- มี scheduled action ชื่อ `BOT Currency Rates Update`
- มีกลุ่มสิทธิ์ `Can View Currency Rate Bar`
- มี config parameter ต่อไปนี้ในระบบ:
  - `autoinfo_currency_rate_bot.enable_mini_bar`
  - `autoinfo_currency_rate_bot.public_xls_url`
  - `autoinfo_currency_rate_bot.mail_schedule_mode`
  - `autoinfo_currency_rate_bot.mail_schedule_start_at`
  - `autoinfo_currency_rate_bot.mail_schedule_end_at`

## การทดสอบแบบ smoke test ที่แนะนำ

1. เปิดใช้งานสกุลเงินต่างประเทศอย่างน้อย 1 สกุลใน Odoo
2. เปิดเอกสารที่รองรับ เช่น quotation, invoice, vendor bill หรือ payment
3. กำหนดสิทธิ์ `Can View Currency Rate Bar` ให้ผู้ใช้ทดสอบ
4. เปิด setting `Enable Currency Rate Mini Bar`
5. ตรวจสอบว่า mini bar แสดงผลเฉพาะผู้ใช้ที่มีสิทธิ์และเฉพาะตอนที่ setting ส่วนกลางถูกเปิด

## เกณฑ์ความสำเร็จของการติดตั้ง

ถือว่าติดตั้งสำเร็จเมื่อ:

- Odoo มองเห็นโมดูลจาก path `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
- ติดตั้งผ่านโดยไม่มี error เรื่อง dependency
- หน้าเอกสารที่รองรับสามารถแสดง mini bar ได้ตามสิทธิ์
- ระบบสามารถสร้างหรือมองเห็น cron และ config parameter ของโมดูลได้ครบ
