# คู่มือการอัปเดต

## ข้อมูลเวอร์ชัน

- โมดูล: `autoinfo_currency_rate_bot`
- เวอร์ชันเป้าหมาย: `15.0.1.3.1`
- path ติดตั้งบน Linux ที่ต้องอัปเดตไฟล์ให้ถูกตำแหน่ง:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## วัตถุประสงค์

เอกสารนี้อธิบายขั้นตอนอัปเดตโมดูลอย่างปลอดภัยเพื่อให้ระบบรับไฟล์เวอร์ชันใหม่ แล้วทำการ upgrade module ในฐานข้อมูลเดิมโดยไม่ข้ามขั้นตอนสำคัญ

## ขั้นตอนการอัปเดต

1. สำรองฐานข้อมูลก่อนทุกครั้ง
2. สำรองไฟล์โมดูลเดิมไว้ หาก environment ใช้งานจริงควรเก็บแพ็กเกจก่อนหน้าไว้แยกต่างหาก
3. แทนที่ source code ของโมดูลที่ path:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

4. restart Odoo service
5. รันคำสั่ง upgrade โมดูล:

```bash
python odoo-bin -c /etc/odoo/odoo.conf -d <database> -u autoinfo_currency_rate_bot --stop-after-init
```

## สิ่งที่เปลี่ยนใน release นี้

### 2026-07-11

- เพิ่มการตั้งเวลาเมลแบบ `One Time` และ `Repeat`
- เพิ่มฟิลด์ `Mail Schedule Start At`, `Mail Schedule End At`, `Mail Repeat Every`, `Mail Repeat Unit`, `Mail Repeat Weekday`
- เพิ่ม runtime guard ให้ cron ปิดตัวเองเมื่อเวลาเลย `Mail Schedule End At`
- ปรับ `ir_cron.xml` เป็น `noupdate` เพื่อไม่ให้ schedule ที่ผู้ใช้ตั้งไว้ถูกรีเซ็ตตอน upgrade
- ปรับเอกสารทั้งหมดให้ย้ำ path ติดตั้ง `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
- ปรับ icon ใหม่ให้ตรงชื่อแอป `AUTO-INFO : Currency Rate Bot`

### 2026-06-17

- เพิ่ม smoke tests สำหรับตรวจรายการสำคัญของโมดูล การลงทะเบียนฟิลด์ และพฤติกรรม sync อัตราจาก BOT
- เพิ่มชุดเอกสารประกอบโมดูลและ asset ที่ใช้ในการแพ็ก
- เพิ่ม icon แบบ static และจัดโครงสร้างโฟลเดอร์ให้เป็นมาตรฐาน
- เพิ่ม dependency `dtr_sales_exchange_rate` และ `dtr_purchase_exchange_rate` เพื่อป้องกันปัญหาติดตั้งล้มเหลวเมื่ออ้างอิงฟิลด์ `exchange_rate`
- ปรับปรุงการเลือกใช้อัตราฝั่งบัญชีให้สม่ำเสมอขึ้น
- กรองค่า `1.0` THB ที่ไม่มีนัยสำคัญออกจากการแสดงผลสกุลเงินต่างประเทศ
- ขยาย compute dependencies เพื่อให้ mini bar refresh ได้เสถียรมากขึ้นเมื่อข้อมูลฝั่งบัญชีเปลี่ยน

## การตรวจสอบหลังอัปเดต

หลัง upgrade แล้ว ให้ตรวจสอบดังนี้:

1. เปิด `Settings` แล้วตรวจว่าบล็อกของโมดูลยังแสดงถูกต้อง
2. เปิดเอกสารขาย 1 รายการ เอกสารซื้อ 1 รายการ invoice หรือ bill 1 รายการ และ payment 1 รายการ
3. ตรวจว่า mini bar ยังทำงานตามสิทธิ์ผู้ใช้และ setting ส่วนกลาง
4. ตรวจว่าเมื่อข้อมูลอัตราฝั่งบัญชีเปลี่ยน การแสดงผลบนเอกสารที่เกี่ยวข้องยังสะท้อนการเปลี่ยนแปลง

## คำแนะนำเพิ่มเติม

- หากมี environment หลายชุด เช่น test, UAT และ production ให้ทดสอบใน test ก่อนเสมอ
- หากระบบไม่เห็นไฟล์ใหม่หลังแทนที่ source ให้ตรวจ path `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot` และ restart service อีกครั้ง
- หากมีปัญหาเรื่อง dependency ให้ตรวจ addons path และรายการโมดูล DTR ที่เกี่ยวข้องก่อนสรุปว่าเป็นปัญหาของโมดูลนี้
