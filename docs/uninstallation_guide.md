# Uninstallation Guide

## Purpose

This guide removes `autoinfo_currency_rate_bot` cleanly from Odoo 15.

## Before You Start

- Make a database backup first
- Confirm that business users no longer need the mini bar or BOT rate sync behavior
- Note that uninstall removes the module records created by this addon, including the dedicated group, views, cron, and configuration parameters

## Uninstall From Apps

1. Log in as an administrator.
2. Open `Apps`.
3. Search for `AutoInfo - Currency Rate BOT`.
4. Open the module card and choose `Uninstall`.
5. Wait for Odoo to reload the registry.

## Command-Line Example

Use Odoo shell when you need a controlled uninstall in a maintenance window:

```python
mod = env['ir.module.module'].search([('name', '=', 'autoinfo_currency_rate_bot')], limit=1)
mod.button_immediate_uninstall()
```

## Expected Result

- The module state becomes `uninstalled`
- The mini bar views are removed
- The dedicated group is removed
- The cron job is removed
- The module-defined configuration parameters are removed

## Recommended Validation After Uninstall

1. Open `Settings > Technical > Scheduled Actions` and confirm the BOT cron is gone.
2. Open `Settings > Users & Companies > Groups` and confirm the dedicated mini-bar group is gone.
3. Open a supported document form and confirm the custom mini bar is no longer rendered.
