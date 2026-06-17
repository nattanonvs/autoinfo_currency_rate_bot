from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    autoinfo_enable_currency_rate_mini_bar = fields.Boolean(
        string='Enable Currency Rate Mini Bar',
        config_parameter='autoinfo_currency_rate_bot.enable_mini_bar',
    )

    def action_bot_update_rates_today(self):
        self.ensure_one()
        self.env['res.currency.rate']._bot_update_rates_for_company(self.company_id, force=True)
