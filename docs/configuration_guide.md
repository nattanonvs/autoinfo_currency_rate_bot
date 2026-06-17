# Configuration Guide

## Functional Settings

Open `Accounting > Configuration > Settings` and locate the `BOT Provider` block.

### Available Options

- `Enable Currency Rate Mini Bar`
  - Configuration parameter: `autoinfo_currency_rate_bot.enable_mini_bar`
  - Purpose: global on/off switch for the mini bar

- `Update Today Rates`
  - Purpose: triggers a forced BOT fetch for the current company

## Technical Parameters

### `autoinfo_currency_rate_bot.enable_mini_bar`

- Type: Boolean
- Default: `True`
- Effect: hides the mini bar for all users when disabled, even if they belong to the viewer group

### `autoinfo_currency_rate_bot.public_xls_url`

- Type: String
- Default: `https://www.thaifxrates.net/ER_XLS_EN.xls`
- Effect: points to the public BOT spreadsheet source parsed by the module

## Security

- Group: `Can View Currency Rate Bar`
- XML ID: `autoinfo_currency_rate_bot.group_currency_rate_bar_viewer`
- Best use: assign only to users who need to read or refresh the mini bar

## Scheduler

- Scheduled action: `BOT Currency Rates Update`
- Behavior: updates rates only after `18:00` Bangkok time unless a manual forced refresh is used

## Best Practices

- Keep the module dependency chain installed before enabling the feature in production.
- Use the global switch to disable the feature temporarily during troubleshooting.
- Restrict refresh access to responsible accounting or operations users.
- Validate the BOT source URL only when the source format changes; do not change it casually.
- Treat the mini bar as a controlled operational view, not as a replacement for accounting review.
