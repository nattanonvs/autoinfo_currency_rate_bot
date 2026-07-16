# คู่มือแก้ปัญหา

## ภาพรวม

เอกสารนี้รวบรวมอาการที่พบบ่อย สาเหตุที่เป็นไปได้ และแนวทางแก้ไขสำหรับ `autoinfo_currency_rate_bot` เพื่อช่วยให้ทีมดูแลระบบวิเคราะห์และแก้ปัญหาได้รวดเร็วขึ้น

ก่อนตรวจอาการเชิงลึก ให้ยืนยันก่อนว่าโมดูลถูกติดตั้งจาก path ที่ถูกต้อง:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## ปัญหาที่พบได้บ่อย

### แหล่งข้อมูลสาธารณะ BOT เปลี่ยนรูปแบบ

อาการ:

- ระบบดึงไฟล์ได้ แต่ไม่สามารถแยกอัตราแลกเปลี่ยนได้ครบ
- mini bar แสดงข้อมูลไม่อัปเดตหรือบางสกุลไม่ขึ้น

สาเหตุที่เป็นไปได้:

- รูปแบบไฟล์ public spreadsheet ของ BOT เปลี่ยนจากเดิม

แนวทางแก้:

1. ตรวจสอบโครงสร้างไฟล์ต้นทางล่าสุด
2. ตรวจสอบ parser ในโมเดลที่เกี่ยวข้องกับการอ่านอัตรา
3. ทดสอบใน environment ทดสอบก่อนนำขึ้นระบบจริง

### ผู้ใช้คาดหวังอัตราวันปัจจุบันก่อนเวลา 18:00

อาการ:

- ผู้ใช้แจ้งว่าอัตราดูเหมือนช้ากว่าที่คาด 1 วัน

คำอธิบาย:

- เป็นพฤติกรรมตามนโยบาย cut-off เวลา `18:00` ตามเวลา Bangkok ที่ออกแบบไว้

แนวทางจัดการ:

- สื่อสารให้ผู้ใช้งานเข้าใจหลักการตัดรอบเวลา
- หากต้องการอัปเดตทันที ให้ผู้มีสิทธิ์ใช้การ refresh แบบ manual ตามขั้นตอนที่กำหนด

## ปัญหาเชิงติดตั้งและสิทธิ์

### ติดตั้งไม่ผ่านเพราะหา `exchange_rate` ไม่เจอในเอกสารขายหรือซื้อ

สาเหตุ:

- dependency ฝั่ง DTR ที่จำเป็นยังไม่พร้อมใน addons path

วิธีแก้:

1. ตรวจสอบว่า addons path มองเห็น `/var/odoo/custom15_autoinfo`
2. ตรวจสอบว่ามีโมดูลต่อไปนี้และพร้อมติดตั้ง:
   - `dtr_exchange_rate`
   - `dtr_sales_exchange_rate`
   - `dtr_purchase_exchange_rate`
3. ติดตั้งหรือแก้ addons path แล้วรันติดตั้ง/อัปเกรดใหม่

### mini bar ไม่แสดง

สาเหตุที่เป็นไปได้:

- ปิด setting ส่วนกลาง `Enable Currency Rate Mini Bar`
- ผู้ใช้ไม่ได้อยู่ใน group `Can View Currency Rate Bar`
- เอกสารไม่มีข้อมูลสกุลเงินต่างประเทศที่ระบบนำมาแสดงได้

วิธีแก้:

1. เปิด setting `Enable Currency Rate Mini Bar`
2. เพิ่มผู้ใช้เข้า group `Can View Currency Rate Bar`
3. ตรวจสอบเอกสารต้นทางและเอกสารบัญชีที่เกี่ยวข้องว่ามี currency context ที่ใช้งานได้จริง

## ปัญหาการ refresh และการเชื่อมต่อ

### กด refresh แล้วไม่สำเร็จ

สาเหตุ:

- Odoo server ออกอินเทอร์เน็ตไม่ได้
- URL ใน `autoinfo_currency_rate_bot.public_xls_url` ไม่ถูกต้องหรือเข้าถึงไม่ได้

วิธีแก้:

1. ทดสอบ network จากเครื่อง Odoo server
2. ตรวจสอบค่า `autoinfo_currency_rate_bot.public_xls_url`
3. เปิด log level อย่างน้อย `info` แล้วลอง refresh ใหม่เพื่อดูข้อความผิดพลาด

## ปัญหาการส่งเมลและ schedule

### เมลไม่ส่งตามเวลา

สาเหตุที่เป็นไปได้:

- `Mail Schedule Start At` ไม่ถูกต้อง
- `Mail Schedule End At` หมดเวลาแล้ว
- cron `BOT Weekly Exchange Rate Mail` ถูกปิด
- ผู้ดูแลเพิ่ง upgrade โมดูล แต่ยังไม่ได้ตรวจค่าตั้งเวลาเดิม

วิธีแก้:

1. เปิด `Accounting > Configuration > Settings`
2. ตรวจ `Mail Schedule Mode`, `Mail Schedule Start At`, `Mail Schedule End At`
3. ตรวจ `Mail Repeat Every`, `Mail Repeat Unit`, และ `Mail Repeat Weekday` ถ้าใช้แบบซ้ำ
4. ตรวจว่า cron `BOT Weekly Exchange Rate Mail` ยัง `Active`
5. ถ้าปิดไปแล้ว ให้แก้เวลาแล้วกด `Save` ใหม่
6. กด `Send Test Now` เพื่อทดสอบว่า flow ส่งเมลยังทำงานได้

### กด Send Test Now แล้วไม่ส่ง

สาเหตุที่เป็นไปได้:

- `BOT Recipient Emails` ยังว่าง
- `BOT Source PDF URL` เข้าถึงไม่ได้
- เครื่องไม่มี `pypdf` หรือ `PyPDF2`
- parse PDF ไม่พบสกุลเงินที่เลือก

วิธีแก้:

1. ตรวจว่าใส่ `BOT Recipient Emails` แล้ว
2. ตรวจว่า URL ของ PDF เปิดได้จากเครื่อง server
3. ติดตั้ง `pypdf` หรือ `PyPDF2`
4. ตรวจ `BOT Currency List Override` ว่าพิมพ์รหัสสกุลเงินถูกต้อง
5. ตรวจ `Last Error` ในหน้า Settings

## ปัญหาในการรันเทสต์

### เทสต์ล้มเหลวใน environment ที่ล็อกสิทธิ์

สาเหตุ:

- runtime เขียน `data_dir` หรือ filestore ของ Odoo ไม่ได้
- addons path รวมโฟลเดอร์ที่พังหรือขาดหายซึ่งไม่เกี่ยวกับโมดูลนี้

วิธีแก้:

1. รันเทสต์ด้วย `--data-dir` ที่เขียนได้จริง
2. ใช้ `--addons-path` แบบขั้นต่ำที่มีเฉพาะโมดูลที่เกี่ยวข้องกับการทดสอบ

## เช็กลิสต์วิเคราะห์ปัญหาแบบเร็ว

1. ตรวจ path โมดูล: `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
2. ตรวจ dependency ครบหรือไม่
3. ตรวจ setting ส่วนกลางและ group สิทธิ์ผู้ใช้
4. ตรวจ cron `BOT Currency Rates Update`
5. ตรวจ cron `BOT Weekly Exchange Rate Mail`
6. ตรวจ network และ URL แหล่งข้อมูล BOT
7. ตรวจ log ของ Odoo รอบเวลาที่เกิดปัญหา
