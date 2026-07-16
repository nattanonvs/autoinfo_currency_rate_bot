from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    @api.model
    def _autoinfo_default_mail_schedule_start_at(self):
        cron = self.env.ref(
            'autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail',
            raise_if_not_found=False,
        )
        if cron and cron.nextcall:
            return fields.Datetime.to_datetime(cron.nextcall)
        return fields.Datetime.now()

    autoinfo_enable_currency_rate_mini_bar = fields.Boolean(
        string='Enable Currency Rate Mini Bar',
        config_parameter='autoinfo_currency_rate_bot.enable_mini_bar',
    )
    autoinfo_bot_source_pdf_url = fields.Char(
        string='BOT Source PDF URL',
        config_parameter='autoinfo_currency_rate_bot.source_pdf_url',
    )
    autoinfo_bot_capture_page_url = fields.Char(
        string='BOT Capture Page URL',
        config_parameter='autoinfo_currency_rate_bot.capture_page_url',
    )
    autoinfo_bot_capture_selector = fields.Char(
        string='BOT Capture Selector',
        config_parameter='autoinfo_currency_rate_bot.capture_selector',
    )
    autoinfo_bot_capture_chromium_executable_path = fields.Char(
        string='BOT Chromium Executable Path',
        config_parameter='autoinfo_currency_rate_bot.capture_chromium_executable_path',
    )
    autoinfo_bot_capture_timeout_seconds = fields.Integer(
        string='BOT Capture Timeout (seconds)',
        config_parameter='autoinfo_currency_rate_bot.capture_timeout_seconds',
        default=30,
    )
    autoinfo_bot_recipient_emails = fields.Char(
        string='BOT Recipient Emails',
        config_parameter='autoinfo_currency_rate_bot.recipient_emails',
    )
    autoinfo_bot_mail_schedule_mode = fields.Selection(
        [('one_time', 'One Time'), ('repeat', 'Repeat')],
        string='Mail Schedule Mode',
        config_parameter='autoinfo_currency_rate_bot.mail_schedule_mode',
        default='repeat',
    )
    autoinfo_bot_mail_schedule_start_at = fields.Datetime(
        string='Mail Schedule Start At',
        config_parameter='autoinfo_currency_rate_bot.mail_schedule_start_at',
        default=_autoinfo_default_mail_schedule_start_at,
    )
    autoinfo_bot_mail_schedule_end_at = fields.Datetime(
        string='Mail Schedule End At',
        config_parameter='autoinfo_currency_rate_bot.mail_schedule_end_at',
    )
    autoinfo_bot_mail_repeat_every = fields.Integer(
        string='Mail Repeat Every',
        config_parameter='autoinfo_currency_rate_bot.mail_repeat_every',
        default=1,
    )
    autoinfo_bot_mail_repeat_unit = fields.Selection(
        [('days', 'Day'), ('weeks', 'Week'), ('months', 'Month')],
        string='Mail Repeat Unit',
        config_parameter='autoinfo_currency_rate_bot.mail_repeat_unit',
        default='weeks',
    )
    autoinfo_bot_mail_repeat_weekday = fields.Selection(
        [
            ('0', 'Monday'),
            ('1', 'Tuesday'),
            ('2', 'Wednesday'),
            ('3', 'Thursday'),
            ('4', 'Friday'),
            ('5', 'Saturday'),
            ('6', 'Sunday'),
        ],
        string='Mail Repeat Weekday',
        config_parameter='autoinfo_currency_rate_bot.mail_repeat_weekday',
        default='0',
    )
    autoinfo_bot_use_default_important_currencies = fields.Boolean(
        string='Use Default Important Currencies',
        config_parameter='autoinfo_currency_rate_bot.use_default_important_currencies',
        default=True,
    )
    autoinfo_bot_currency_list_override = fields.Char(
        string='BOT Currency List Override',
        config_parameter='autoinfo_currency_rate_bot.currency_list_override',
    )
    autoinfo_bot_last_fetch_at = fields.Datetime(
        string='Last Fetch At',
        readonly=True,
        config_parameter='autoinfo_currency_rate_bot.last_fetch_at',
    )
    autoinfo_bot_last_capture_at = fields.Datetime(
        string='Last Capture At',
        readonly=True,
        config_parameter='autoinfo_currency_rate_bot.last_capture_at',
    )
    autoinfo_bot_last_send_at = fields.Datetime(
        string='Last Send At',
        readonly=True,
        config_parameter='autoinfo_currency_rate_bot.last_send_at',
    )
    autoinfo_bot_last_error = fields.Char(
        string='Last Error',
        readonly=True,
        config_parameter='autoinfo_currency_rate_bot.last_error',
    )

    def action_bot_update_rates_today(self):
        self.ensure_one()
        self.env['res.currency.rate']._bot_update_rates_for_company(self.company_id, force=True)

    def action_send_bot_rate_email_test(self):
        self.ensure_one()
        return self.env['autoinfo.currency.rate.mailer'].send_weekly_rate_email()

    def set_values(self):
        self.ensure_one()
        if not self.autoinfo_bot_mail_schedule_start_at:
            self.autoinfo_bot_mail_schedule_start_at = (
                self._autoinfo_default_mail_schedule_start_at()
            )
        self._autoinfo_validate_mail_schedule()
        res = super().set_values()
        self._autoinfo_sync_mail_schedule_cron()
        return res

    def _autoinfo_validate_mail_schedule(self):
        self.ensure_one()
        if not self.autoinfo_bot_mail_schedule_start_at:
            raise UserError('Mail schedule start time is required.')
        if self.autoinfo_bot_mail_schedule_mode == 'repeat':
            if self.autoinfo_bot_mail_repeat_every < 1:
                raise UserError('Mail repeat value must be at least 1.')
            if (
                self.autoinfo_bot_mail_repeat_unit == 'weeks'
                and not self.autoinfo_bot_mail_repeat_weekday
            ):
                raise UserError('Mail repeat weekday is required for weekly schedule.')
        if (
            self.autoinfo_bot_mail_schedule_end_at
            and self.autoinfo_bot_mail_schedule_end_at
            <= self.autoinfo_bot_mail_schedule_start_at
        ):
            raise UserError('Mail schedule end time must be later than start time.')

    def _autoinfo_get_mail_cron(self):
        self.ensure_one()
        return self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')

    def _autoinfo_sync_mail_schedule_cron(self):
        self.ensure_one()
        cron = self._autoinfo_get_mail_cron()
        cron.write(self._autoinfo_build_mail_cron_values())

    def _autoinfo_build_mail_cron_values(self):
        self.ensure_one()
        start_at = self.autoinfo_bot_mail_schedule_start_at
        if self.autoinfo_bot_mail_schedule_mode == 'one_time':
            return {
                'active': True,
                'numbercall': 1,
                'interval_number': 1,
                'interval_type': 'days',
                'nextcall': fields.Datetime.to_string(start_at),
            }
        return {
            'active': True,
            'numbercall': -1,
            'interval_number': self.autoinfo_bot_mail_repeat_every,
            'interval_type': self.autoinfo_bot_mail_repeat_unit,
            'nextcall': fields.Datetime.to_string(
                self._autoinfo_get_first_schedule_datetime()
            ),
        }

    def _autoinfo_get_first_schedule_datetime(self):
        self.ensure_one()
        start_at = self.autoinfo_bot_mail_schedule_start_at
        if self.autoinfo_bot_mail_repeat_unit != 'weeks':
            return start_at
        target_weekday = int(self.autoinfo_bot_mail_repeat_weekday or '0')
        current_weekday = start_at.weekday()
        delta_days = (target_weekday - current_weekday) % 7
        return start_at + relativedelta(days=delta_days)

    def _autoinfo_disable_mail_cron_if_expired(self):
        self.ensure_one()
        if not self.autoinfo_bot_mail_schedule_end_at:
            return False
        if fields.Datetime.now() <= self.autoinfo_bot_mail_schedule_end_at:
            return False
        cron = self._autoinfo_get_mail_cron()
        cron.write({'active': False})
        return True

    @api.model
    def cron_send_weekly_rate_email(self):
        settings = self.create({})
        if settings._autoinfo_disable_mail_cron_if_expired():
            return True
        return self.env['autoinfo.currency.rate.mailer'].send_weekly_rate_email()
