import datetime

import pytz

from odoo import fields, models


class ResCurrency(models.Model):
    _inherit = 'res.currency'

    def _get_rates(self, company, date):
        date_value = fields.Date.to_date(date)
        tz = pytz.timezone('Asia/Bangkok')
        now_local = datetime.datetime.now(tz)
        if date_value and date_value == now_local.date() and now_local.time() < datetime.time(18, 0, 0):
            date_value = date_value - datetime.timedelta(days=1)
        return super()._get_rates(company, date_value)
