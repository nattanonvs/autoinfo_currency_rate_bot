import base64
import io
import json
import logging
import os
import re
from datetime import datetime

import requests
from psycopg2 import IntegrityError

from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class CurrencyRateMailer(models.AbstractModel):
    _name = 'autoinfo.currency.rate.mailer'
    _description = 'BOT Exchange Rate Mailer'

    @api.model
    def _parse_recipient_emails(self, raw_value):
        parts = re.split(r'[\n,;]+', raw_value or '')
        return [part.strip() for part in parts if part and part.strip()]

    @api.model
    def _select_currency_codes(self, settings):
        raw_override = (settings or {}).get('currency_list_override') or ''
        if raw_override.strip():
            parts = re.split(r'[\n,;]+', raw_override)
            return [part.strip().upper() for part in parts if part and part.strip()]
        if (settings or {}).get('use_default_important_currencies', True):
            return ['USD', 'EUR', 'GBP', 'JPY', 'CNY']
        return []

    @api.model
    def _normalize_official_rates(self, payload, selected_codes):
        selected = set(selected_codes or [])
        rows = []
        for row in (payload or {}).get('rows', []):
            code = (row.get('currency_code') or '').upper()
            if selected and code not in selected:
                continue
            rows.append({
                'currency_code': code,
                'currency_name': row.get('currency_name') or '',
                'unit': row.get('unit') or '',
                'middle_rate': row.get('middle_rate'),
            })
        return {
            'source_url': (payload or {}).get('source_url') or '',
            'rate_date': (payload or {}).get('rate_date') or '',
            'rows': rows,
            'raw_payload': payload or {},
        }

    @api.model
    def _get_capture_settings(self):
        icp = self.env['ir.config_parameter'].sudo()
        settings = {
            'page_url': icp.get_param('autoinfo_currency_rate_bot.capture_page_url', ''),
            'selector': icp.get_param('autoinfo_currency_rate_bot.capture_selector', ''),
            'timeout': int(
                icp.get_param('autoinfo_currency_rate_bot.capture_timeout_seconds', '30') or 30
            ),
            'chromium_executable_path': icp.get_param(
                'autoinfo_currency_rate_bot.capture_chromium_executable_path', ''
            ),
            'recipient_emails': self._parse_recipient_emails(
                icp.get_param('autoinfo_currency_rate_bot.recipient_emails', '')
            ),
        }
        if not settings['page_url']:
            raise UserError(_('BOT capture page URL is required.'))
        if not settings['selector']:
            raise UserError(_('BOT capture selector is required.'))
        if not settings['recipient_emails']:
            raise UserError(_('At least one recipient email is required.'))
        return settings

    @api.model
    def _get_pdf_mail_settings(self):
        icp = self.env['ir.config_parameter'].sudo()
        settings = {
            'source_pdf_url': icp.get_param(
                'autoinfo_currency_rate_bot.source_pdf_url',
                'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            ),
            'recipient_emails': self._parse_recipient_emails(
                icp.get_param('autoinfo_currency_rate_bot.recipient_emails', '')
            ),
            'use_default_important_currencies': str(
                icp.get_param('autoinfo_currency_rate_bot.use_default_important_currencies', 'True')
            ).lower() in ('1', 'true', 'yes', 'on'),
            'currency_list_override': icp.get_param(
                'autoinfo_currency_rate_bot.currency_list_override',
                '',
            ),
        }
        if not settings['recipient_emails']:
            raise UserError(_('At least one recipient email is required.'))
        return settings

    @api.model
    def _set_status(self, **values):
        icp = self.env['ir.config_parameter'].sudo()
        for key, value in values.items():
            full_key = 'autoinfo_currency_rate_bot.%s' % key
            if isinstance(value, datetime):
                value = fields.Datetime.to_string(value)
            elif value in (None, False):
                value = ''
            else:
                value = str(value)

            param = icp.search([('key', '=', full_key)], limit=1)
            if param:
                param.write({'value': value})
                continue

            with self.env.cr.savepoint():
                try:
                    icp.create({
                        'key': full_key,
                        'value': value,
                    })
                except IntegrityError:
                    param = icp.search([('key', '=', full_key)], limit=1)
                    if not param:
                        raise
                    param.write({'value': value})
        icp.clear_caches()

    @api.model
    def _set_status_in_new_cursor(self, **values):
        with self.env.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            env['autoinfo.currency.rate.mailer']._set_status(**values)
            cr.commit()

    @api.model
    def _resolve_chromium_executable_path(self, settings):
        configured = (settings or {}).get('chromium_executable_path') or ''
        candidates = [configured] if configured else []
        candidates += [
            '/usr/bin/chromium',
            '/usr/bin/chromium-browser',
            '/snap/bin/chromium',
            '/usr/bin/google-chrome',
        ]
        for candidate in candidates:
            if not candidate:
                continue
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
        return ''

    @api.model
    def _capture_rate_table_png(self, settings):
        try:
            from playwright.sync_api import Error as PlaywrightError
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError as err:
            raise UserError(
                _(
                    'Playwright is not installed on this Odoo server. '
                    'Install the Python package and browser binaries first.'
                )
            ) from err

        timeout_ms = max(int(settings.get('timeout') or 30), 1) * 1000
        browser = None
        try:
            with sync_playwright() as playwright:
                launch_kwargs = {'headless': True}
                executable_path = self._resolve_chromium_executable_path(settings)
                if executable_path:
                    launch_kwargs['executable_path'] = executable_path
                browser = playwright.chromium.launch(**launch_kwargs)
                page = browser.new_page()
                page.goto(
                    settings['page_url'],
                    wait_until='domcontentloaded',
                    timeout=timeout_ms,
                )
                for cookie_button_name in (
                    'ยอมรับการ ใช้งานคุกกี้ ที่จำเป็นเท่านั้น',
                    'ยอมรับการ ใช้งานคุกกี้ ที่แนะนำ',
                ):
                    try:
                        page.get_by_role('button', name=cookie_button_name).click(timeout=1000)
                        break
                    except (PlaywrightTimeoutError, PlaywrightError):
                        continue
                try:
                    element = page.wait_for_selector(
                        settings['selector'],
                        state='visible',
                        timeout=timeout_ms,
                    )
                except PlaywrightTimeoutError as err:
                    raise UserError(
                        _('Timed out waiting for BOT capture selector: %s') % settings['selector']
                    ) from err

                if not element:
                    raise UserError(_('BOT capture selector was not found: %s') % settings['selector'])

                png_bytes = element.screenshot(type='png')
        except UserError:
            raise
        except PlaywrightError as err:
            raise UserError(_('BOT capture failed: %s') % str(err)) from err
        finally:
            if browser:
                try:
                    browser.close()
                except Exception:
                    _logger.warning('Failed to close Playwright browser cleanly.', exc_info=True)

        if not png_bytes:
            raise UserError(_('BOT capture returned an empty PNG image.'))
        capture_token = fields.Datetime.now().strftime('%Y%m%d-%H%M%S')
        return png_bytes, capture_token

    @api.model
    def _build_mail_values(self, settings, png_bytes, capture_token):
        filename = 'bot-exchange-rate-%s.png' % capture_token
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(png_bytes).decode('ascii'),
            'mimetype': 'image/png',
        })
        captured_at = fields.Datetime.now()
        return {
            'subject': 'BOT Exchange Rate - %s' % fields.Date.context_today(self),
            'body_html': '<p>Weekly BOT exchange rate image.</p>'
            '<p>Captured at %s</p>'
            '<p><a href="%s">%s</a></p>' % (
                captured_at,
                settings['page_url'],
                settings['page_url'],
            ),
            'email_to': ','.join(settings['recipient_emails']),
            'attachment_ids': [(4, attachment.id)],
        }

    @api.model
    def _build_official_html_mail_values(self, settings, normalized, capture_token):
        raw_filename = 'bot-official-rates-%s.json' % capture_token
        attachment = self.env['ir.attachment'].create({
            'name': raw_filename,
            'type': 'binary',
            'datas': base64.b64encode(
                json.dumps(
                    (normalized or {}).get('raw_payload', {}),
                    ensure_ascii=False,
                ).encode('utf-8')
            ).decode('ascii'),
            'mimetype': 'application/json',
        })
        rows_html = ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                row.get('currency_code', ''),
                row.get('currency_name', ''),
                row.get('unit', ''),
                row.get('middle_rate', ''),
            )
            for row in (normalized or {}).get('rows', [])
        )
        body_html = (
            '<p>Official BOT exchange rate summary.</p>'
            '<p>Rate date: %s</p>'
            '<p>Source: <a href="%s">%s</a></p>'
            '<table border="1" cellpadding="4" cellspacing="0">'
            '<thead><tr><th>Code</th><th>Name</th><th>Unit</th><th>Rate</th></tr></thead>'
            '<tbody>%s</tbody></table>'
        ) % (
            (normalized or {}).get('rate_date', ''),
            (normalized or {}).get('source_url', ''),
            (normalized or {}).get('source_url', ''),
            rows_html,
        )
        return {
            'subject': 'BOT Exchange Rate - %s' % ((normalized or {}).get('rate_date', '')),
            'body_html': body_html,
            'email_to': ','.join((settings or {}).get('recipient_emails', [])),
            'attachment_ids': [(4, attachment.id)],
        }

    @api.model
    def _build_pdf_html_mail_values(self, settings, normalized, source, capture_token):
        filename = 'bot-exchange-rate-%s.pdf' % capture_token
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode((source or {}).get('pdf_bytes', b'')).decode('ascii'),
            'mimetype': 'application/pdf',
        })
        rows_html = ''.join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                row.get('currency_code', ''),
                row.get('currency_name', ''),
                row.get('unit', ''),
                row.get('buying_sight_bill', ''),
                row.get('buying_transfer', ''),
                row.get('average_selling_rate', ''),
            )
            for row in (normalized or {}).get('rows', [])
        )
        body_html = (
            '<p>Official BOT exchange rate summary.</p>'
            '<p>Rate date: %s</p>'
            '<p>Source: <a href="%s">%s</a></p>'
            '<table border="1" cellpadding="4" cellspacing="0">'
            '<thead><tr><th>Code</th><th>Name</th><th>Unit</th><th>Buying Sight Bill</th>'
            '<th>Buying Transfer</th><th>Average Selling Rate</th></tr></thead>'
            '<tbody>%s</tbody></table>'
        ) % (
            (normalized or {}).get('rate_date', ''),
            (normalized or {}).get('source_url', ''),
            (normalized or {}).get('source_url', ''),
            rows_html,
        )
        return {
            'subject': 'BOT Exchange Rate - %s' % ((normalized or {}).get('rate_date', '')),
            'body_html': body_html,
            'email_to': ','.join((settings or {}).get('recipient_emails', [])),
            'attachment_ids': [(4, attachment.id)],
        }

    @api.model
    def _fetch_pdf_source(self, settings):
        source_url = (settings or {}).get('source_pdf_url') or 'https://www.thaifxrates.net/ER_PDF_EN.pdf'
        response = requests.get(source_url, timeout=60)
        response.raise_for_status()
        return {
            'source_url': source_url,
            'pdf_bytes': response.content,
        }

    @api.model
    def _normalize_pdf_text_for_parsing(self, pdf_text):
        text = (pdf_text or '').replace('\r\n', '\n').replace('\r', '\n').replace('\xa0', ' ')
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r' *\n *', '\n', text)
        text = re.sub(r'\n+', '\n', text)
        return text.strip()

    @api.model
    def _parse_pdf_text_to_rates(self, pdf_text, selected_codes):
        text = self._normalize_pdf_text_for_parsing(pdf_text)
        selected = {code.strip().upper() for code in (selected_codes or []) if code and code.strip()}
        anchor_codes = [code.strip().upper() for code in (selected_codes or []) if code and code.strip()]
        if not anchor_codes:
            anchor_codes = ['USD', 'EUR', 'GBP', 'JPY', 'CNY']

        rate_date = ''
        date_match = re.search(
            r'Foreign Exchange Rates as of\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})',
            text,
            re.IGNORECASE,
        )
        if date_match:
            rate_date = datetime.strptime(date_match.group(1), '%d %B %Y').strftime('%Y-%m-%d')

        rows = []
        if text and anchor_codes:
            code_pattern = r'\b(?:%s)\b' % '|'.join(re.escape(code) for code in anchor_codes)
            matches = list(re.finditer(code_pattern, text))
            seen_codes = set()
            for index, match in enumerate(matches):
                currency_code = match.group(0).upper()
                if currency_code in seen_codes:
                    continue
                if selected and currency_code not in selected:
                    continue

                next_anchor_start = matches[index + 1].start() if index + 1 < len(matches) else len(text)
                suffix_text = text[match.end():next_anchor_start]
                number_matches = re.findall(r'\d+\.\d+', suffix_text)
                if len(number_matches) < 3:
                    continue

                prefix_text = text[:match.start()]
                prefix_lines = [line.strip() for line in prefix_text.split('\n') if line.strip()]
                currency_name = prefix_lines[-1] if prefix_lines else currency_code

                nearby_text = '%s %s' % (currency_name, suffix_text[:80])
                unit = 1
                unit_match = re.search(r'\((\d+)\s+[^)]*\)', nearby_text, re.IGNORECASE)
                if not unit_match:
                    unit_match = re.search(r'\b(\d+)\s+Yen\b', nearby_text, re.IGNORECASE)
                if unit_match:
                    unit = int(unit_match.group(1))
                    currency_name = re.sub(r'\s*\([^)]*\)', '', currency_name).strip()

                rows.append({
                    'currency_code': currency_code,
                    'currency_name': currency_name,
                    'unit': unit,
                    'buying_sight_bill': float(number_matches[0]),
                    'buying_transfer': float(number_matches[1]),
                    'average_selling_rate': float(number_matches[2]),
                })
                seen_codes.add(currency_code)

        return {
            'rate_date': rate_date,
            'rows': rows,
        }

    @api.model
    def _pdf_text_extractor_backends(self):
        return (
            ('pypdf', 'PdfReader'),
            ('PyPDF2', 'PdfReader'),
        )

    @api.model
    def _extract_text_from_pdf(self, pdf_bytes):
        for module_name, reader_name in self._pdf_text_extractor_backends():
            try:
                module = __import__(module_name, fromlist=[reader_name])
            except ImportError:
                continue

            reader_class = getattr(module, reader_name, None)
            if not reader_class:
                continue

            reader = reader_class(io.BytesIO(pdf_bytes or b''))
            text_parts = []
            for page in getattr(reader, 'pages', []):
                page_text = (page.extract_text() or '').strip()
                if page_text:
                    text_parts.append(page_text)
            text = '\n'.join(text_parts).strip()
            if not text:
                raise UserError(_('PDF text extraction returned no usable text.'))
            return text

        raise UserError(_('No supported PDF text extraction library is available in this environment.'))

    @api.model
    def send_weekly_rate_email(self):
        try:
            # Manual send path stays schedule-agnostic; cron expiry is handled upstream.
            settings = self._get_pdf_mail_settings()
            selected_codes = self._select_currency_codes(settings)
            source = self._fetch_pdf_source(settings)
            pdf_text = self._extract_text_from_pdf(source.get('pdf_bytes'))
            normalized = self._parse_pdf_text_to_rates(pdf_text, selected_codes)
            normalized['source_url'] = source.get('source_url', '')
            if not normalized['rows']:
                raise UserError(_('No selected currencies were found in the official source.'))
            capture_token = fields.Datetime.now().strftime('%Y%m%d-%H%M%S')
            mail_values = self._build_pdf_html_mail_values(settings, normalized, source, capture_token)
            mail = self.env['mail.mail'].create(mail_values)
            mail.send()
            now_value = fields.Datetime.now()
            self._set_status(
                last_fetch_at=now_value,
                last_capture_at=now_value,
                last_send_at=now_value,
                last_error='',
            )
            return mail
        except Exception as err:
            _logger.exception('BOT weekly rate email failed')
            self._set_status_in_new_cursor(last_error=str(err))
            raise
