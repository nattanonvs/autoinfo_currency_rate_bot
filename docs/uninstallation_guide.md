# คู่มือการถอนการติดตั้ง

## วัตถุประสงค์

เอกสารนี้อธิบายวิธีถอนการติดตั้ง `autoinfo_currency_rate_bot` ออกจาก Odoo 15 อย่างปลอดภัย เพื่อให้ registry, view, group, cron และ parameter ที่มาจากโมดูลถูกลบออกจากระบบอย่างถูกต้อง

## สิ่งที่ต้องตรวจสอบก่อนถอนการติดตั้ง

- สำรองฐานข้อมูลก่อนทุกครั้ง
- ยืนยันว่าผู้ใช้งานธุรกิจไม่ต้องใช้งาน mini bar หรือการ sync อัตราจาก BOT แล้ว
- ยืนยันว่าไม่มีแผนงานที่ยังอ้างอิงพฤติกรรมของโมดูลนี้อยู่
- ตรวจสอบให้แน่ใจว่า source ของโมดูลที่เกี่ยวข้องอยู่ที่ path เดิม:

```text
/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot
```

## ถอนการติดตั้งจากหน้า Apps

1. เข้าระบบด้วยผู้ดูแล
2. เปิดเมนู `Apps`
3. ค้นหา `AUTO-INFO : Currency Rate Bot`
4. เปิดหน้าโมดูลแล้วกด `Uninstall`
5. รอให้ Odoo reload registry จนเสร็จ

## ตัวอย่างถอนการติดตั้งด้วย Odoo shell

หากต้องถอนใน maintenance window หรืออยากควบคุมขั้นตอนผ่าน shell ให้ใช้แนวทางนี้:

```python
mod = env['ir.module.module'].search([('name', '=', 'autoinfo_currency_rate_bot')], limit=1)
mod.button_immediate_uninstall()
```

## ผลลัพธ์ที่คาดหวัง

เมื่อถอนสำเร็จ ควรเกิดผลดังนี้:

- สถานะโมดูลเป็น `uninstalled`
- mini bar view ที่มาจากโมดูลถูกลบออก
- group `Can View Currency Rate Bar` ถูกลบออก
- scheduled action `BOT Currency Rates Update` ถูกลบออก
- scheduled action `BOT Weekly Exchange Rate Mail` ถูกลบออก
- parameter ที่โมดูลสร้างไว้ถูกลบออกจากระบบ

## การตรวจสอบหลังถอนการติดตั้ง

1. เปิด `Settings > Technical > Scheduled Actions` แล้วตรวจว่า cron ของ BOT หายไปแล้ว
2. เปิด `Settings > Users & Companies > Groups` แล้วตรวจว่า group mini bar หายไปแล้ว
3. เปิดเอกสารที่เคยรองรับแล้วตรวจว่าไม่มี custom mini bar แสดงอีก
4. หากไม่ได้ใช้โมดูลนี้ต่อแล้ว สามารถลบ source code ออกจาก path `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot` ได้ในขั้นตอนดูแลระบบภายหลัง

## หมายเหตุ

- การถอนโมดูลไม่ใช่การย้อนข้อมูลธุรกิจทั้งหมดโดยอัตโนมัติ แต่เป็นการลบองค์ประกอบที่โมดูลสร้างใน registry และ metadata ของระบบ
- หากมีระบบ downstream หรือคู่มือภายในที่อ้างอิงโมดูลนี้ ควรปรับเอกสารภายในให้สอดคล้องหลังถอนการติดตั้ง
