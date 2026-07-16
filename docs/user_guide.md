# คู่มือผู้ใช้

## 1. โมดูลนี้คืออะไร

โมดูลนี้ช่วยดึงอัตราแลกเปลี่ยนจากธนาคารแห่งประเทศไทย แสดง mini bar ในเอกสาร Odoo และส่งอีเมลสรุปอัตราแลกเปลี่ยนแบบ HTML โดยอ่านข้อมูลจากไฟล์ PDF ทางการ

สำหรับการส่งอีเมลจากหน้า `Settings` ในเวอร์ชันปัจจุบัน ระบบใช้ `BOT PDF HTML mail flow` เป็นหลัก ไม่ได้จับภาพหน้าเว็บเพื่อส่งอีเมลใน flow นี้

## 2. โมดูลนี้ทำอะไรได้บ้าง

- อัปเดตอัตราแลกเปลี่ยนจาก BOT
- แสดง mini bar ในเอกสารที่รองรับ
- ส่งอีเมล HTML สรุปอัตราแลกเปลี่ยนจากข้อมูลใน PDF
- แนบไฟล์ PDF ต้นฉบับไปกับอีเมล
- ให้ผู้ดูแลตั้งค่ารายชื่อผู้รับและรายการสกุลเงินที่ต้องการส่งได้

## 3. ก่อนเริ่มต้องมีอะไรบ้าง

1. ต้องติดตั้งโมดูลนี้แล้ว
2. ต้องมีสิทธิ์ผู้ดูแลระบบเพื่อแก้ค่าใน `Accounting > Configuration > Settings`
3. ถ้าจะใช้ `BOT PDF HTML mail flow` ต้องมี Python package `pypdf` หรือ `PyPDF2` อย่างน้อยหนึ่งตัวบนเซิร์ฟเวอร์
4. ถ้าจะใช้ `PNG capture flow` แยกต่างหาก ต้องติดตั้ง `playwright` และ browser binaries เพิ่มเติม

## 4. วิธีใช้งานทีละขั้น

### เปิด mini bar

1. ไปที่ `Accounting`
2. ไปที่ `Configuration`
3. กด `Settings`
4. หาส่วน `BOT Provider`
5. ติ๊ก `Enable Currency Rate Mini Bar`
6. กดบันทึก

### ตั้งค่า BOT PDF HTML mail flow

1. อยู่ที่หน้า `Settings`
2. หาส่วน `BOT Provider`
3. ใส่ `BOT Source PDF URL`
4. ใส่อีเมลผู้รับใน `BOT Recipient Emails`
5. เลือกว่าจะใช้ `Use Default Important Currencies` หรือไม่
6. ถ้าต้องการกำหนดรายการเอง ให้ใส่ `BOT Currency List Override`
7. กดบันทึก

### ตั้งเวลาส่งเมล

1. ไปที่หน้า `Settings`
2. หาส่วน `BOT Provider`
3. เลือก `Mail Schedule Mode`
4. ถ้าต้องการส่งครั้งเดียว ให้เลือก `One Time`
5. ถ้าต้องการส่งซ้ำ ให้เลือก `Repeat`
6. กำหนดวันและเวลาเริ่มที่ `Mail Schedule Start At`
7. ถ้าต้องการให้หยุดส่งอัตโนมัติ ให้ใส่ `Mail Schedule End At`
8. ถ้าเป็นแบบส่งซ้ำ ให้ใส่ `Mail Repeat Every` และ `Mail Repeat Unit`
9. ถ้าเลือก `Week` ใน `Mail Repeat Unit` ให้เลือกวันใน `Mail Repeat Weekday`
10. กดบันทึกเพื่อให้ระบบอัปเดต cron ส่งเมล

หมายเหตุสำคัญ

- ถ้าเลือก `One Time` ระบบจะตั้ง cron ให้ส่งตาม `Mail Schedule Start At` เพียงครั้งเดียว
- ถ้าเลือก `Repeat` ระบบจะส่งซ้ำตามค่าที่กำหนดใน `Mail Repeat Every` และ `Mail Repeat Unit`
- ถ้า `Mail Schedule End At` เลยเวลาที่กำหนดแล้ว cron ส่งเมลจะถูกปิดอัตโนมัติ
- ปุ่ม `Send Test Now` ยังใช้สำหรับทดสอบส่งทันที ไม่ได้รอเวลาตาม schedule

ค่า `Use Default Important Currencies` จะเลือกสกุลเงินเริ่มต้นดังนี้

1. `USD`
2. `EUR`
3. `GBP`
4. `JPY`
5. `CNY`

ถ้าใส่ `BOT Currency List Override` ระบบจะใช้รายการที่กรอกแทนชุดค่าเริ่มต้น

### ส่งทดสอบ

1. อยู่ที่หน้า `Settings`
2. หาส่วน `BOT Provider`
3. กดปุ่ม `Send Test Now`
4. ระบบจะดาวน์โหลดไฟล์จาก `BOT Source PDF URL`
5. ระบบจะอ่านข้อความจาก PDF และสร้างอีเมล HTML
6. ระบบจะส่งอีเมลไปยัง `BOT Recipient Emails`
7. เปิดดูค่า `Last Fetch At`, `Last Capture At`, `Last Send At`, และ `Last Error`

## 5. ตัวอย่างค่าที่แนะนำ

ตัวอย่างค่าที่แนะนำสำหรับ `BOT PDF HTML mail flow`

1. `BOT Source PDF URL`
   - `https://www.thaifxrates.net/ER_PDF_EN.pdf`
2. `BOT Recipient Emails`
   - `jurepornk@auto-info.co.th`
   - `boss1@example.com,boss2@example.com`
3. `Use Default Important Currencies`
   - เปิดใช้งาน ถ้าต้องการส่งเฉพาะ `USD`, `EUR`, `GBP`, `JPY`, `CNY`
4. `BOT Currency List Override`
   - `USD,EUR,JPY`

## 6. ฟิลด์ที่เกี่ยวและไม่เกี่ยวกับ PDF mail flow

ฟิลด์ที่ใช้จริงกับ `BOT PDF HTML mail flow`

- `BOT Source PDF URL`
- `BOT Recipient Emails`
- `Use Default Important Currencies`
- `BOT Currency List Override`
- `Last Fetch At`
- `Last Capture At`
- `Last Send At`
- `Last Error`

ฟิลด์ที่อยู่ในหน้าเดียวกันแต่ใช้กับ `PNG capture flow`

- `BOT Capture Page URL`
- `BOT Capture Selector`
- `BOT Chromium Executable Path`
- `BOT Capture Timeout (seconds)`

## 7. สิ่งที่ต้องระวัง

- ค่าทั้งหมดใน `BOT Provider` ใช้ร่วมกันทั้งฐานข้อมูล ไม่ได้แยกตามบริษัท
- ถ้า `BOT Recipient Emails` ว่าง ระบบจะไม่ส่งอีเมล
- ถ้าเซิร์ฟเวอร์ไม่มี `pypdf` และ `PyPDF2` ทั้งคู่ ระบบจะอ่าน PDF ไม่ได้
- ถ้า PDF ต้นทางเปลี่ยนรูปแบบจนดึงข้อความไม่ได้ ระบบจะไม่สร้างตารางสรุป
- ถ้า `BOT Currency List Override` ระบุรหัสที่ไม่มีในเอกสารต้นทาง ระบบอาจไม่พบสกุลเงินที่เลือกเลย
- ค่า `Last Capture At` ใน flow นี้ถูกใช้เป็นเวลาที่ process สำเร็จ แม้จะไม่ได้มีการจับภาพหน้าเว็บจริง

## 8. ถ้ามีปัญหา

1. ดูช่อง `Last Error` ก่อนเสมอ
2. เช็กว่า `BOT Source PDF URL` เปิดได้จริงและดาวน์โหลด PDF ได้
3. เช็กว่าเซิร์ฟเวอร์มี `pypdf` หรือ `PyPDF2`
4. เช็กว่า `BOT Recipient Emails` กรอกถูกต้อง
5. ถ้าใช้ `BOT Currency List Override` ให้เช็กรหัสสกุลเงินว่าอยู่ใน PDF จริง
6. ลองกด `Send Test Now` ใหม่หลังแก้ค่า

## 9. สรุปสั้น

- โมดูลนี้ช่วยอัปเดตเรทและแสดงเรทในเอกสาร
- flow อีเมลหลักปัจจุบันคือ `PDF HTML mail flow`
- ระบบส่งอีเมล HTML พร้อมตารางสรุปและแนบไฟล์ PDF ต้นฉบับ
- ถ้าตั้งค่า `BOT Source PDF URL`, `BOT Recipient Emails` และรายการสกุลเงินถูก ก็ใช้งานได้
