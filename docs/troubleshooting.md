# Troubleshooting

## Known Issues

### BOT public source format changes

If the public spreadsheet format changes significantly, the parser may stop extracting rates correctly. Review `res_currency_rate.py` and validate the source structure before deploying a fix.

### Rate before 18:00 Bangkok time

If users expect the current-day rate before `18:00`, the result will appear to lag by one day. This is intentional and follows the cut-off rule.

## Possible Issues

### Module installation fails with missing `exchange_rate` on sales or purchase documents

Cause:

- Required DTR sale or purchase exchange-rate module is missing from the dependency chain

Resolution:

- Ensure `dtr_exchange_rate`, `dtr_sales_exchange_rate`, and `dtr_purchase_exchange_rate` are available and installable from the configured addons paths

### Mini bar does not appear

Cause:

- The global switch is disabled
- The user is not in the dedicated viewer group
- The document chain has no meaningful foreign currency to show

Resolution:

- Enable `Enable Currency Rate Mini Bar`
- Assign `Can View Currency Rate Bar` to the user
- Verify the related source or accounting documents contain a usable foreign-currency context

### Manual refresh fails

Cause:

- Network access to the BOT public source is unavailable
- The configured URL is invalid

Resolution:

- Verify internet access from the Odoo server
- Check `autoinfo_currency_rate_bot.public_xls_url`
- Retry with server logs enabled at `info` or above

### Automated tests fail in a locked-down environment

Cause:

- Test runtime cannot write to the default Odoo `data_dir` or filestore location

Resolution:

- Run tests with a writable `--data-dir`
- Use a minimal `--addons-path` if the shared environment contains broken or missing addon folders unrelated to this module
