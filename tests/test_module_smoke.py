from pathlib import Path
from unittest.mock import patch

from odoo import fields
from odoo.tests.common import TransactionCase


class TestAutoInfoCurrencyRateBot(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.rate_model = cls.env['res.currency.rate']

    def test_module_records_exist(self):
        self.assertEqual(
            self.env['ir.config_parameter'].sudo().get_param('autoinfo_currency_rate_bot.enable_mini_bar'),
            'True',
        )
        self.assertTrue(self.env.ref('autoinfo_currency_rate_bot.group_currency_rate_bar_viewer'))
        self.assertTrue(self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_update_rates'))

    def test_currency_bar_fields_are_registered(self):
        expected_fields = {
            'autoinfo_currency_bar_show',
            'autoinfo_currency_bar_currency_id',
            'autoinfo_currency_bar_rate_date',
            'autoinfo_currency_bar_rate',
            'autoinfo_currency_bar_last_update',
        }
        for model_name in ('account.move', 'account.payment', 'sale.order', 'purchase.order'):
            model = self.env[model_name]
            self.assertTrue(expected_fields.issubset(model._fields))

        self.assertIn('autoinfo_enable_currency_rate_mini_bar', self.env['res.config.settings']._fields)

    def test_mail_capture_settings_are_registered(self):
        expected_fields = {
            'autoinfo_bot_source_pdf_url',
            'autoinfo_bot_capture_page_url',
            'autoinfo_bot_capture_selector',
            'autoinfo_bot_capture_chromium_executable_path',
            'autoinfo_bot_capture_timeout_seconds',
            'autoinfo_bot_recipient_emails',
            'autoinfo_bot_use_default_important_currencies',
            'autoinfo_bot_currency_list_override',
            'autoinfo_bot_mail_schedule_mode',
            'autoinfo_bot_mail_schedule_start_at',
            'autoinfo_bot_mail_schedule_end_at',
            'autoinfo_bot_mail_repeat_every',
            'autoinfo_bot_mail_repeat_unit',
            'autoinfo_bot_mail_repeat_weekday',
            'autoinfo_bot_last_fetch_at',
            'autoinfo_bot_last_capture_at',
            'autoinfo_bot_last_send_at',
            'autoinfo_bot_last_error',
        }
        self.assertTrue(expected_fields.issubset(self.env['res.config.settings']._fields))
        icp = self.env['ir.config_parameter'].sudo()
        self.assertEqual(
            icp.get_param('autoinfo_currency_rate_bot.capture_page_url'),
            'https://www.bot.or.th/th/statistics/exchange-rate.html',
        )
        self.assertEqual(
            icp.get_param('autoinfo_currency_rate_bot.capture_timeout_seconds'),
            '30',
        )
        settings_model = self.env['res.config.settings']
        self.assertEqual(settings_model._fields['autoinfo_bot_recipient_emails'].type, 'char')
        self.assertEqual(settings_model._fields['autoinfo_bot_mail_schedule_mode'].type, 'selection')
        self.assertEqual(settings_model._fields['autoinfo_bot_mail_schedule_start_at'].type, 'datetime')
        self.assertEqual(settings_model._fields['autoinfo_bot_last_error'].type, 'char')

    def test_mail_schedule_settings_are_registered(self):
        expected_fields = {
            'autoinfo_bot_mail_schedule_mode',
            'autoinfo_bot_mail_schedule_start_at',
            'autoinfo_bot_mail_schedule_end_at',
            'autoinfo_bot_mail_repeat_every',
            'autoinfo_bot_mail_repeat_unit',
            'autoinfo_bot_mail_repeat_weekday',
        }
        settings_model = self.env['res.config.settings']
        self.assertTrue(expected_fields.issubset(settings_model._fields))
        self.assertEqual(settings_model._fields['autoinfo_bot_mail_schedule_mode'].type, 'selection')
        self.assertEqual(settings_model._fields['autoinfo_bot_mail_schedule_start_at'].type, 'datetime')

    def test_weekly_mail_cron_exists(self):
        cron = self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')
        self.assertEqual(cron.interval_number, 1)
        self.assertEqual(cron.interval_type, 'weeks')
        self.assertEqual(cron.code, "model.cron_send_weekly_rate_email()")

    def test_mail_cron_xml_keeps_single_schedule_baseline(self):
        module_root = Path(__file__).resolve().parents[1]
        xml_content = (module_root / 'data' / 'ir_cron.xml').read_text(encoding='utf-8')
        self.assertIn('<odoo noupdate="1">', xml_content)
        self.assertIn('id="ir_cron_bot_weekly_rate_mail"', xml_content)
        self.assertIn("<field name=\"interval_type\">weeks</field>", xml_content)
        self.assertIn("<field name=\"numbercall\">-1</field>", xml_content)
        self.assertNotIn('<field name="nextcall"', xml_content)

    def test_ir_config_parameter_xml_uses_upgrade_safe_set_param(self):
        module_root = Path(__file__).resolve().parents[1]
        xml_content = (module_root / 'data' / 'ir_config_parameter.xml').read_text(encoding='utf-8')
        self.assertIn('name="set_param"', xml_content)
        self.assertNotIn('<record id="', xml_content)

    def test_settings_view_wires_send_test_action_and_status_fields(self):
        view = self.env.ref('autoinfo_currency_rate_bot.res_config_settings_view_form')
        arch = view.arch_db
        self.assertIn('action_send_bot_rate_email_test', arch)
        self.assertIn('autoinfo_bot_source_pdf_url', arch)
        self.assertIn('autoinfo_bot_capture_chromium_executable_path', arch)
        self.assertIn('autoinfo_bot_use_default_important_currencies', arch)
        self.assertIn('autoinfo_bot_currency_list_override', arch)
        self.assertIn('autoinfo_bot_mail_schedule_mode', arch)
        self.assertIn('autoinfo_bot_mail_schedule_start_at', arch)
        self.assertIn('autoinfo_bot_mail_schedule_end_at', arch)
        self.assertIn('autoinfo_bot_mail_repeat_every', arch)
        self.assertIn('autoinfo_bot_mail_repeat_unit', arch)
        self.assertIn('autoinfo_bot_mail_repeat_weekday', arch)
        self.assertIn("attrs=\"{'invisible'", arch)
        self.assertIn('autoinfo_bot_last_fetch_at', arch)
        self.assertIn('autoinfo_bot_last_capture_at', arch)
        self.assertIn('autoinfo_bot_last_send_at', arch)
        self.assertIn('autoinfo_bot_last_error', arch)

    def test_settings_view_wires_schedule_fields(self):
        view = self.env.ref('autoinfo_currency_rate_bot.res_config_settings_view_form')
        arch = view.arch_db
        self.assertIn('autoinfo_bot_mail_schedule_mode', arch)
        self.assertIn('autoinfo_bot_mail_schedule_start_at', arch)
        self.assertIn('autoinfo_bot_mail_schedule_end_at', arch)
        self.assertIn('autoinfo_bot_mail_repeat_every', arch)
        self.assertIn('autoinfo_bot_mail_repeat_unit', arch)
        self.assertIn('autoinfo_bot_mail_repeat_weekday', arch)

    def test_related_payments_does_not_search_non_stored_reconciled_fields(self):
        from odoo.addons.autoinfo_currency_rate_bot.models.business_documents import _autoinfo_related_payments

        moves = self.env['account.move'].browse([999999])

        def mocked_payment_search(model, domain, limit=None, order=None, count=False):
            domain_text = str(domain)
            self.assertNotIn('reconciled_invoice_ids', domain_text)
            self.assertNotIn('reconciled_bill_ids', domain_text)
            return self.env['account.payment']

        with patch.object(type(self.env['account.partial.reconcile']), 'search', return_value=self.env['account.partial.reconcile']):
            with patch.object(type(self.env['account.payment']), 'search', side_effect=mocked_payment_search):
                _autoinfo_related_payments(self.env, moves)

    def test_bot_update_rates_for_company_creates_and_updates_rates(self):
        foreign_currency = self.env['res.currency'].search(
            [('active', '=', True), ('id', '!=', self.company.currency_id.id)],
            limit=1,
        )
        if not foreign_currency:
            foreign_currency = self.env.ref('base.USD')
            foreign_currency.active = True

        rate_date = fields.Date.today()
        first_mapping = {
            'THB': 1.0,
            self.company.currency_id.name: 32.0,
            foreign_currency.name: 40.0,
        }
        second_mapping = dict(first_mapping, **{foreign_currency.name: 20.0})

        with patch.object(type(self.rate_model), '_bot_public_fetch_thb_per_1', return_value=(rate_date, first_mapping)):
            self.rate_model._bot_update_rates_for_company(self.company, force=True)

        first_rate = self.rate_model.search(
            [
                ('company_id', '=', self.company.id),
                ('currency_id', '=', foreign_currency.id),
                ('name', '=', rate_date),
            ],
            limit=1,
        )
        self.assertTrue(first_rate)
        self.assertAlmostEqual(first_rate.rate, 32.0 / 40.0)
        self.assertEqual(self.company.autoinfo_currency_rate_last_rate_date, rate_date)
        self.assertTrue(self.company.autoinfo_currency_rate_last_update)

        with patch.object(type(self.rate_model), '_bot_public_fetch_thb_per_1', return_value=(rate_date, second_mapping)):
            self.rate_model._bot_update_rates_for_company(self.company, force=True)

        first_rate.invalidate_cache(['rate'])
        self.assertAlmostEqual(first_rate.rate, 32.0 / 20.0)
