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
