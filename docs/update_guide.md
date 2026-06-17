# Update Guide

## Current Version

- Module: `autoinfo_currency_rate_bot`
- Target version: `15.0.1.2.0`

## Update Procedure

1. Back up the database.
2. Replace the module source with the updated package.
3. Restart the Odoo service.
4. Upgrade the module:

```bash
python odoo-bin -c /etc/odoo/odoo.conf -d <database> -u autoinfo_currency_rate_bot --stop-after-init
```

## What Changed In This Release

### 2026-06-17

- Feature additions:
  - Added smoke tests for module records, field registration, and BOT rate synchronization logic
  - Added complete module documentation and packaging assets
  - Added a static module icon and standardized folder layout
- Bug fixes:
  - Added `dtr_sales_exchange_rate` and `dtr_purchase_exchange_rate` to the module dependency list to prevent installation failure when `exchange_rate` is referenced on sales and purchase documents
- Refactoring:
  - Improved accounting-rate resolution so related accounting documents are considered more consistently
  - Filtered default `1.0` THB accounting rates when they are not meaningful for foreign-currency display
  - Expanded compute dependencies so the mini bar refreshes more reliably after accounting-side changes

## Post-Update Validation

Run the following checks after upgrade:

1. Open `Settings` and confirm the module block still appears correctly.
2. Open one sales document, one purchase document, one invoice or bill, and one payment.
3. Verify the mini bar still respects the user group and global enable/disable setting.
4. Confirm that accounting-side exchange-rate changes are reflected on related documents.
