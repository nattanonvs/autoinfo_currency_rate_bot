from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    autoinfo_currency_rate_last_update = fields.Datetime(readonly=True)
    autoinfo_currency_rate_last_rate_date = fields.Date(readonly=True)
