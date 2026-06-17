# Usage Guide

## Beginner

Use this module when you need to see a compact foreign-currency-to-THB reference on supported Odoo documents.

### What You Will See

- A mini bar on supported forms
- The document foreign currency against `THB`
- The effective rate date
- The last successful BOT update timestamp
- A refresh button for authorized users

### Supported Documents

- Customer invoices and vendor bills
- Payments
- Sales orders and quotations
- Purchase orders and requests based on the purchase form inheritance

## Intermediate

### How The Effective Rate Is Chosen

1. If related accounting documents define a meaningful exchange rate, the latest accounting update wins.
2. If accounting documents do not define a usable rate yet, the module falls back to the source document date and currency logic.
3. If Odoo requests rates for the current day before `18:00` Bangkok time, the previous day rate is used.

### Manual Refresh

Users in the dedicated mini-bar group can click the refresh button to trigger a forced BOT rate update for the current company.

## Admin

### Required Access Setup

1. Enable the setting `Enable Currency Rate Mini Bar`.
2. Assign the group `Can View Currency Rate Bar` only to users who should see and refresh the bar.

### Recommended Admin Workflow

1. Keep the mini bar disabled while testing in a new environment.
2. Enable it only after verifying that DTR exchange-rate dependencies are present.
3. Use the refresh button or the scheduled action to update rates after the BOT source is available.

## Practical Notes

- The mini bar is intentionally lightweight and does not replace accounting posting logic.
- The display is informational and follows the accounting-first rule requested for related document chains.
