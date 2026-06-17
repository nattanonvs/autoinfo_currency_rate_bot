# Installation Guide

## Purpose

This guide installs `autoinfo_currency_rate_bot` on Odoo 15 with the expected DTR exchange-rate dependencies.

## Prerequisites

- Odoo `15.0`
- PostgreSQL access for the target database
- Addons paths that include:
  - `/var/odoo/custom15_autoinfo`
  - paths that expose `dtr_exchange_rate`, `dtr_sales_exchange_rate`, and `dtr_purchase_exchange_rate`
- No custom modifications to Odoo core are required

## Deploy The Module

1. Copy the module folder to:
   - Linux: `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
   - Windows workspace used for packaging: `c:\odoo\addons_custom\autoinfo_currency_rate_bot`
2. Restart Odoo or reload the server process after the files are in place.
3. Update the Apps list.

## Install From Apps

1. Log in as an administrator.
2. Open `Apps`.
3. Search for `AutoInfo - Currency Rate BOT`.
4. Click `Install`.

## Command-Line Installation Example

```bash
python odoo-bin -c /etc/odoo/odoo.conf -d <clean_db> -i autoinfo_currency_rate_bot --without-demo=all --stop-after-init
```

## Post-Install Checks

Verify the following after installation:

- The settings page contains the `BOT Provider` block
- The cron `BOT Currency Rates Update` exists
- The security group `Can View Currency Rate Bar` exists
- The configuration parameters below exist:
  - `autoinfo_currency_rate_bot.enable_mini_bar`
  - `autoinfo_currency_rate_bot.public_xls_url`

## Recommended Smoke Validation

1. Enable a foreign currency in Odoo.
2. Open a supported form such as quotation, invoice, vendor bill, or payment.
3. Assign the group `Can View Currency Rate Bar` to a test user.
4. Confirm that the mini bar appears only when the global setting is enabled and the user belongs to the dedicated group.
