import datetime
import logging
import re

from lxml import etree
import pytz
import requests

from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class ResCurrencyRate(models.Model):
    _inherit = 'res.currency.rate'

    @api.model
    def cron_bot_update_rates(self):
        tz = pytz.timezone('Asia/Bangkok')
        now_local = datetime.datetime.now(tz)
        if now_local.time() < datetime.time(18, 0, 0):
            return
        for company in self.env['res.company'].search([]):
            try:
                self._bot_update_rates_for_company(company)
            except Exception:
                _logger.exception('BOT rate update failed for company_id=%s', company.id)

    @api.model
    def _bot_public_xls_url(self):
        return (
            self.env['ir.config_parameter']
            .sudo()
            .get_param('autoinfo_currency_rate_bot.public_xls_url')
            or 'https://www.thaifxrates.net/ER_XLS_EN.xls'
        )

    @api.model
    def _bot_public_fix_xls_xml(self, content):
        if content.startswith(b'<xml version>'):
            parts = content.split(b'\n', 1)
            content = parts[1] if len(parts) > 1 else content
        content = re.sub(
            br'urn:schemas-\s+microsoft-com:office:excel',
            b'urn:schemas-microsoft-com:office:excel',
            content,
        )
        return content

    @api.model
    def _bot_public_row_values(self, row, ns):
        vals = []
        idx_attr = '{urn:schemas-microsoft-com:office:spreadsheet}Index'
        col_pos = 1
        for cell in row.findall('ss:Cell', namespaces=ns):
            col_index = cell.get(idx_attr)
            if col_index:
                col_pos = int(col_index)
            while len(vals) < (col_pos - 1):
                vals.append('')
            data = cell.find('ss:Data', namespaces=ns)
            vals.append(data.text if data is not None else '')
            col_pos += 1
        while vals and not (vals[-1] or '').strip():
            vals.pop()
        return vals

    @api.model
    def _bot_public_parse_date(self, text):
        if not text:
            return None
        m = re.search(r'(\d{1,2}\s+[A-Za-z]+\s+\d{4})', text)
        if not m:
            return None
        return datetime.datetime.strptime(m.group(1), '%d %B %Y').date()

    @api.model
    def _bot_public_get_unit_from_country(self, country_text):
        if not country_text:
            return 1.0
        m = re.search(r'\((\d+)\s', country_text)
        return float(m.group(1)) if m else 1.0

    @api.model
    def _bot_public_fetch_thb_per_1(self):
        url = self._bot_public_xls_url()
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        content = self._bot_public_fix_xls_xml(response.content)
        parser = etree.XMLParser(recover=True)
        root = etree.fromstring(content, parser=parser)

        ns = {'ss': 'urn:schemas-microsoft-com:office:spreadsheet'}
        rows = root.findall('.//ss:Table/ss:Row', namespaces=ns)

        doc_date = None
        for row in rows[:10]:
            vals = self._bot_public_row_values(row, ns)
            if not vals:
                continue
            doc_date = self._bot_public_parse_date(' '.join(vals))
            if doc_date:
                break
        if not doc_date:
            return None, {}

        thb_per_1 = {'THB': 1.0}
        for row in rows:
            vals = self._bot_public_row_values(row, ns)
            if len(vals) < 4:
                continue
            country = (vals[0] or '').strip()
            currency = (vals[1] or '').strip()
            if not (currency and len(currency) == 3):
                continue
            unit = self._bot_public_get_unit_from_country(country)
            if len(vals) >= 5 and (vals[3] or '').strip():
                try:
                    thb_per_unit = float(vals[3])
                except ValueError:
                    continue
                thb_per_1[currency] = thb_per_unit / unit
                continue
            if len(vals) >= 4 and (vals[2] or '').strip():
                try:
                    thb_per_unit = float(vals[2])
                except ValueError:
                    continue
                thb_per_1.setdefault(currency, thb_per_unit / unit)
        return doc_date, thb_per_1

    @api.model
    def _bot_update_rates_for_company(self, company, force=False):
        tz = pytz.timezone('Asia/Bangkok')
        now_local = datetime.datetime.now(tz)
        if not force and now_local.time() < datetime.time(18, 0, 0):
            return
        target_date = now_local.date()
        base_currency = company.currency_id.name
        currencies = self.env['res.currency'].search([('active', '=', True)])
        rate_date, thb_per_1 = self._bot_public_fetch_thb_per_1()
        if not thb_per_1:
            return
        if not rate_date or rate_date > target_date:
            return
        base_thb_per_1 = thb_per_1.get(base_currency)
        if not base_thb_per_1:
            return
        company_rates = []
        for currency in currencies:
            if currency == company.currency_id:
                continue
            currency_thb_per_1 = thb_per_1.get(currency.name)
            if not currency_thb_per_1:
                continue
            rate = base_thb_per_1 / currency_thb_per_1
            company_rates.append((currency, rate))
        for currency, rate in company_rates:
            existing = self.sudo().search(
                [
                    ('company_id', '=', company.id),
                    ('currency_id', '=', currency.id),
                    ('name', '=', rate_date),
                ],
                limit=1,
            )
            vals = {
                'company_id': company.id,
                'currency_id': currency.id,
                'name': rate_date,
                'rate': rate,
            }
            if existing:
                existing.write(vals)
            else:
                self.sudo().create(vals)
        if company_rates:
            company.sudo().write(
                {
                    'autoinfo_currency_rate_last_update': fields.Datetime.now(),
                    'autoinfo_currency_rate_last_rate_date': rate_date,
                }
            )
