# AutoInfo Currency Rate BOT

`autoinfo_currency_rate_bot` is an Odoo 15 addon that synchronizes daily currency rates from the public Bank of Thailand source, applies the 18:00 Bangkok cut-off policy, and exposes a lightweight currency-rate mini bar on accounting, sales, and purchase documents.

## Scope Analysis

- Scope type: Single-module refactor
- Target module: `autoinfo_currency_rate_bot`
- Odoo version: `15.0`
- Development path in this workspace: `c:\odoo\addons_custom\autoinfo_currency_rate_bot`
- Linux deployment target: `/var/odoo/custom15_autoinfo/autoinfo_currency_rate_bot`
- Export target: `C:\odoo\APPreadytouse\backup`

## Main Features

- Fetches daily rates from the public BOT exchange-rate spreadsheet source
- Applies the Bangkok 18:00 cut-off when Odoo requests rates for the current day
- Stores historical rates in `res.currency.rate`
- Adds a configurable mini bar for `account.move`, `account.payment`, `sale.order`, and `purchase.order`
- Uses the latest accounting exchange rate as the primary source when related accounting documents exist
- Falls back to source-document rate logic when accounting documents do not define a meaningful rate
- Restricts mini bar visibility to the dedicated security group and global system setting

## Dependencies

- `account`
- `sale`
- `purchase`
- `dtr_exchange_rate`
- `dtr_sales_exchange_rate`
- `dtr_purchase_exchange_rate`

## Validation Summary

- Install test: passed on clean database with `--without-demo=all`
- Module smoke tests: passed (`3` tests, `0` failed, `0` errors)
- Uninstall test: passed through Odoo ORM shell
- External BOT calls were not executed during automated validation; tests mocked the public fetch layer

## Documentation

- [Installation Guide](docs/installation_guide.md)
- [Uninstallation Guide](docs/uninstallation_guide.md)
- [Update Guide](docs/update_guide.md)
- [Usage Guide](docs/usage_guide.md)
- [Configuration Guide](docs/configuration_guide.md)
- [Troubleshooting](docs/troubleshooting.md)

## Ownership

- Module type: Extended internal module
- Original owner: The Auto-Info Co., Ltd.
- Current maintainer: The Auto-Info Co., Ltd.

## Credits

Development Team: The Auto-Info Co., Ltd. : Dev Team / Mr. Nattanon Vinyangkoon - Project conception, implementation, and thorough review of all deliverables.

AI Coding Assistant: TRAE SOLO / MICROSOFT 365 COPILOT - Utilized to support code generation and productivity improvements under human oversight.

## Timeline And Change Log

### 2026-06-17

- Feature additions: Added module smoke tests for metadata and BOT sync behavior; added complete module documentation set; added module icon and standardized package structure
- Bug fixes: Corrected missing DTR sale/purchase exchange-rate dependencies so install no longer fails on `exchange_rate` field resolution
- Refactoring: Hardened accounting-rate resolver behavior, expanded dependency tracking for mini bar recomputation, and filtered non-meaningful `1.0` THB accounting rates from overriding foreign-currency display
