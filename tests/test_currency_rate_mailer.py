import builtins
from datetime import datetime
from types import ModuleType
from unittest.mock import Mock, patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestCurrencyRateMailer(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.mailer = cls.env['autoinfo.currency.rate.mailer']
        cls.icp = cls.env['ir.config_parameter'].sudo()

    def test_parse_recipient_emails_normalizes_commas_and_newlines(self):
        emails = self.mailer._parse_recipient_emails("boss1@example.com,\n boss2@example.com \n")
        self.assertEqual(emails, ['boss1@example.com', 'boss2@example.com'])

    def test_validate_settings_raises_when_selector_missing(self):
        self.icp.set_param('autoinfo_currency_rate_bot.capture_page_url', 'https://www.bot.or.th/')
        self.icp.set_param('autoinfo_currency_rate_bot.capture_selector', '')
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')

        with self.assertRaises(UserError):
            self.mailer._get_capture_settings()

    def test_get_capture_settings_includes_chromium_executable_path(self):
        self.icp.set_param('autoinfo_currency_rate_bot.capture_page_url', 'https://www.bot.or.th/')
        self.icp.set_param('autoinfo_currency_rate_bot.capture_selector', 'table')
        self.icp.set_param('autoinfo_currency_rate_bot.capture_timeout_seconds', '30')
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param(
            'autoinfo_currency_rate_bot.capture_chromium_executable_path',
            '/usr/bin/chromium',
        )

        settings = self.mailer._get_capture_settings()

        self.assertEqual(settings.get('chromium_executable_path'), '/usr/bin/chromium')

    def test_select_currency_codes_uses_default_set_when_override_empty(self):
        self.assertEqual(
            self.mailer._select_currency_codes({
                'use_default_important_currencies': True,
                'currency_list_override': '',
            }),
            ['USD', 'EUR', 'GBP', 'JPY', 'CNY'],
        )

    def test_select_currency_codes_uses_override_when_provided(self):
        self.assertEqual(
            self.mailer._select_currency_codes({
                'use_default_important_currencies': True,
                'currency_list_override': 'usd, eur ,jpy',
            }),
            ['USD', 'EUR', 'JPY'],
        )

    def test_normalize_official_rates_returns_selected_rows(self):
        payload = {
            'source_url': 'https://example.bot',
            'rate_date': '2026-07-10',
            'rows': [
                {'currency_code': 'USD', 'currency_name': 'US Dollar', 'unit': 1, 'middle_rate': 36.1},
                {'currency_code': 'EUR', 'currency_name': 'Euro', 'unit': 1, 'middle_rate': 39.2},
                {'currency_code': 'KRW', 'currency_name': 'Won', 'unit': 100, 'middle_rate': 2.7},
            ],
        }

        result = self.mailer._normalize_official_rates(payload, ['USD', 'EUR'])

        self.assertEqual([row['currency_code'] for row in result['rows']], ['USD', 'EUR'])
        self.assertEqual(result['rate_date'], '2026-07-10')

    def test_build_official_html_mail_contains_table_and_source(self):
        normalized = {
            'source_url': 'https://example.bot',
            'rate_date': '2026-07-10',
            'rows': [
                {'currency_code': 'USD', 'currency_name': 'US Dollar', 'unit': 1, 'middle_rate': 36.1},
            ],
            'raw_payload': {'ok': True},
        }

        mail_values = self.mailer._build_official_html_mail_values(
            {'recipient_emails': ['boss@example.com']},
            normalized,
            '20260710-073000',
        )
        attachment = self.env['ir.attachment'].browse(mail_values['attachment_ids'][0][1])

        self.assertIn('<table', mail_values['body_html'])
        self.assertIn('USD', mail_values['body_html'])
        self.assertIn('https://example.bot', mail_values['body_html'])
        self.assertEqual(mail_values['email_to'], 'boss@example.com')
        self.assertEqual(attachment.name, 'bot-official-rates-20260710-073000.json')
        self.assertEqual(attachment.mimetype, 'application/json')

    def test_fetch_pdf_source_downloads_pdf_bytes(self):
        settings = {'source_pdf_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf'}
        fake_response = Mock(status_code=200, content=b'%PDF-test', raise_for_status=Mock())

        with patch('requests.get', return_value=fake_response):
            source = self.mailer._fetch_pdf_source(settings)

        self.assertEqual(source['pdf_bytes'], b'%PDF-test')
        self.assertEqual(source['source_url'], 'https://www.thaifxrates.net/ER_PDF_EN.pdf')

    def test_parse_pdf_text_extracts_selected_currency_rows(self):
        pdf_text = '''
Foreign Exchange Rates as of 17 April 2025
UNITED STATES USD 32.9675 33.0618 33.3900
UNITED KINGDOM GBP 43.3642 43.4938 44.3401
EURO ZONE EUR 37.2646 37.3695 38.1184
JAPAN (100 Yen) JPY 22.8482 22.9487 23.6369
CHINA CNY 4.4478 4.4799 4.6131
'''

        result = self.mailer._parse_pdf_text_to_rates(pdf_text, ['USD', 'EUR', 'JPY'])

        self.assertEqual([row['currency_code'] for row in result['rows']], ['USD', 'EUR', 'JPY'])
        self.assertEqual(result['rate_date'], '2025-04-17')

    def test_parse_pdf_text_extracts_selected_currency_rows_when_code_and_numbers_are_split(self):
        pdf_text = '''
Foreign Exchange Rates as of 17 April 2025
UNITED STATES
USD
32.9675 33.0618 33.3900
EURO ZONE
EUR
37.2646 37.3695 38.1184
'''

        result = self.mailer._parse_pdf_text_to_rates(pdf_text, ['USD', 'EUR'])

        self.assertEqual([row['currency_code'] for row in result['rows']], ['USD', 'EUR'])
        self.assertEqual(result['rate_date'], '2025-04-17')

    def test_parse_pdf_text_returns_partial_success_when_only_some_selected_codes_exist(self):
        pdf_text = '''
Foreign Exchange Rates as of 17 April 2025
UNITED STATES USD 32.9675 33.0618 33.3900
'''

        result = self.mailer._parse_pdf_text_to_rates(pdf_text, ['USD', 'EUR'])

        self.assertEqual([row['currency_code'] for row in result['rows']], ['USD'])

    def test_parse_pdf_text_extracts_jpy_unit_as_100(self):
        pdf_text = '''
Foreign Exchange Rates as of 17 April 2025
JAPAN
JPY
100 Yen
22.8482 22.9487 23.6369
'''

        result = self.mailer._parse_pdf_text_to_rates(pdf_text, ['JPY'])

        self.assertEqual(result['rows'][0]['currency_code'], 'JPY')
        self.assertEqual(result['rows'][0]['unit'], 100)

    def test_build_pdf_html_mail_attaches_original_pdf(self):
        normalized = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'rate_date': '2025-04-17',
            'rows': [
                {
                    'currency_code': 'USD',
                    'currency_name': 'United States',
                    'unit': 1,
                    'buying_sight_bill': 32.9675,
                    'buying_transfer': 33.0618,
                    'average_selling_rate': 33.3900,
                },
            ],
        }
        source = {'pdf_bytes': b'%PDF-test'}

        values = self.mailer._build_pdf_html_mail_values(
            {'recipient_emails': ['boss@example.com']},
            normalized,
            source,
            '20250417-180000',
        )
        attachment = self.env['ir.attachment'].browse(values['attachment_ids'][0][1])

        self.assertIn('<table', values['body_html'])
        self.assertIn('USD', values['body_html'])
        self.assertEqual(values['email_to'], 'boss@example.com')
        self.assertTrue(values['attachment_ids'])
        self.assertEqual(attachment.name, 'bot-exchange-rate-20250417-180000.pdf')
        self.assertEqual(attachment.mimetype, 'application/pdf')

    def _build_fake_pdf_reader_module(self, page_texts):
        class FakePage:
            def __init__(self, text):
                self._text = text

            def extract_text(self):
                return self._text

        class FakeReader:
            def __init__(self, stream):
                self.stream = stream
                self.pages = [FakePage(text) for text in page_texts]

        module = ModuleType('fake_pdf_backend')
        module.PdfReader = FakeReader
        return module

    def test_extract_text_from_pdf_uses_available_backend(self):
        fake_module = self._build_fake_pdf_reader_module([
            'Foreign Exchange Rates as of 17 April 2025',
            'UNITED STATES USD 32.9675 33.0618 33.3900',
        ])
        real_import = builtins.__import__

        def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == 'pypdf':
                return fake_module
            return real_import(name, globals, locals, fromlist, level)

        with patch.object(
            type(self.mailer),
            '_pdf_text_extractor_backends',
            return_value=(('pypdf', 'PdfReader'),),
            create=True,
        ), patch('builtins.__import__', side_effect=fake_import):
            text = self.mailer._extract_text_from_pdf(b'%PDF-test')

        self.assertIn('Foreign Exchange Rates as of 17 April 2025', text)
        self.assertIn('UNITED STATES USD 32.9675 33.0618 33.3900', text)

    def test_extract_text_from_pdf_raises_usererror_when_no_supported_backend_exists(self):
        real_import = builtins.__import__

        def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == 'missingpdf':
                raise ImportError('No module named missingpdf')
            return real_import(name, globals, locals, fromlist, level)

        with patch.object(
            type(self.mailer),
            '_pdf_text_extractor_backends',
            return_value=(('missingpdf', 'PdfReader'),),
            create=True,
        ), patch('builtins.__import__', side_effect=fake_import):
            with self.assertRaisesRegex(
                UserError,
                'No supported PDF text extraction library is available in this environment.',
            ):
                self.mailer._extract_text_from_pdf(b'%PDF-test')

    def test_extract_text_from_pdf_raises_usererror_when_backend_returns_no_text(self):
        fake_module = self._build_fake_pdf_reader_module(['', '  ', None])
        real_import = builtins.__import__

        def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == 'pypdf':
                return fake_module
            return real_import(name, globals, locals, fromlist, level)

        with patch.object(
            type(self.mailer),
            '_pdf_text_extractor_backends',
            return_value=(('pypdf', 'PdfReader'),),
            create=True,
        ), patch('builtins.__import__', side_effect=fake_import):
            with self.assertRaisesRegex(
                UserError,
                'PDF text extraction returned no usable text.',
            ):
                self.mailer._extract_text_from_pdf(b'%PDF-test')

    def _build_fake_playwright_sync_api(self, screenshot_bytes=b'png-bytes'):
        element = Mock()
        element.screenshot.return_value = screenshot_bytes

        cookie_locator = Mock()
        cookie_locator.click.return_value = None

        page = Mock()
        page.wait_for_selector.return_value = element
        page.get_by_role.return_value = cookie_locator

        browser = Mock()
        browser.new_page.return_value = page

        chromium = Mock()
        chromium.launch.return_value = browser

        playwright = Mock()
        playwright.chromium = chromium

        context_manager = Mock()
        context_manager.__enter__ = Mock(return_value=playwright)
        context_manager.__exit__ = Mock(return_value=False)

        sync_playwright = Mock(return_value=context_manager)

        class FakePlaywrightError(Exception):
            pass

        class FakeTimeoutError(FakePlaywrightError):
            pass

        sync_api = ModuleType('playwright.sync_api')
        sync_api.sync_playwright = sync_playwright
        sync_api.Error = FakePlaywrightError
        sync_api.TimeoutError = FakeTimeoutError

        package = ModuleType('playwright')
        package.sync_api = sync_api

        return {
            'package': package,
            'sync_api': sync_api,
            'sync_playwright': sync_playwright,
            'playwright': playwright,
            'chromium': chromium,
            'browser': browser,
            'page': page,
            'element': element,
            'cookie_locator': cookie_locator,
            'FakePlaywrightError': FakePlaywrightError,
            'FakeTimeoutError': FakeTimeoutError,
        }

    def test_capture_rate_table_png_uses_playwright_element_screenshot(self):
        fake = self._build_fake_playwright_sync_api(screenshot_bytes=b'captured-png')
        settings = {
            'page_url': 'https://www.bot.or.th/th/financial-markets/exchange-rate.html',
            'selector': 'table.exchange-rate',
            'timeout': 15,
        }

        with patch.dict(
            'sys.modules',
            {
                'playwright': fake['package'],
                'playwright.sync_api': fake['sync_api'],
            },
        ), patch('odoo.fields.Datetime.now', return_value=datetime(2026, 6, 30, 7, 30, 45)):
            png_bytes, capture_token = self.mailer._capture_rate_table_png(settings)

        self.assertEqual(png_bytes, b'captured-png')
        self.assertEqual(capture_token, '20260630-073045')
        fake['sync_playwright'].assert_called_once_with()
        fake['chromium'].launch.assert_called_once_with(headless=True)
        fake['page'].goto.assert_called_once_with(
            settings['page_url'],
            wait_until='domcontentloaded',
            timeout=15000,
        )
        fake['page'].get_by_role.assert_called_with(
            'button',
            name='ยอมรับการ ใช้งานคุกกี้ ที่จำเป็นเท่านั้น',
        )
        fake['cookie_locator'].click.assert_called_once_with(timeout=1000)
        fake['page'].wait_for_selector.assert_called_once_with(
            settings['selector'],
            state='visible',
            timeout=15000,
        )
        fake['element'].screenshot.assert_called_once_with(type='png')
        fake['browser'].close.assert_called_once_with()

    def test_capture_rate_table_png_raises_usererror_when_playwright_missing(self):
        settings = {
            'page_url': 'https://www.bot.or.th/',
            'selector': 'table',
            'timeout': 30,
        }
        real_import = builtins.__import__

        def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == 'playwright.sync_api':
                raise ImportError('No module named playwright')
            return real_import(name, globals, locals, fromlist, level)

        with patch('builtins.__import__', side_effect=fake_import):
            with self.assertRaisesRegex(
                UserError,
                'Playwright is not installed on this Odoo server.',
            ):
                self.mailer._capture_rate_table_png(settings)

    def test_capture_rate_table_png_raises_usererror_when_selector_times_out(self):
        fake = self._build_fake_playwright_sync_api()
        fake['page'].wait_for_selector.side_effect = fake['FakeTimeoutError']('timeout')
        settings = {
            'page_url': 'https://www.bot.or.th/',
            'selector': 'table.exchange-rate',
            'timeout': 12,
        }

        with patch.dict(
            'sys.modules',
            {
                'playwright': fake['package'],
                'playwright.sync_api': fake['sync_api'],
            },
        ):
            with self.assertRaisesRegex(
                UserError,
                'Timed out waiting for BOT capture selector: table.exchange-rate',
            ):
                self.mailer._capture_rate_table_png(settings)

    def test_capture_rate_table_png_uses_configured_chromium_executable_path_when_valid(self):
        fake = self._build_fake_playwright_sync_api(screenshot_bytes=b'captured-png')
        settings = {
            'page_url': 'https://www.bot.or.th/',
            'selector': 'table.exchange-rate',
            'timeout': 15,
            'chromium_executable_path': '/usr/bin/chromium',
        }

        with patch.dict(
            'sys.modules',
            {
                'playwright': fake['package'],
                'playwright.sync_api': fake['sync_api'],
            },
        ), patch('os.path.isfile', return_value=True), patch('os.access', return_value=True):
            png_bytes, _token = self.mailer._capture_rate_table_png(settings)

        self.assertEqual(png_bytes, b'captured-png')
        fake['chromium'].launch.assert_called_once()
        _args, kwargs = fake['chromium'].launch.call_args
        self.assertEqual(kwargs.get('executable_path'), '/usr/bin/chromium')
        self.assertEqual(kwargs.get('headless'), True)

    def test_capture_rate_table_png_ignores_invalid_configured_path(self):
        fake = self._build_fake_playwright_sync_api(screenshot_bytes=b'captured-png')
        settings = {
            'page_url': 'https://www.bot.or.th/',
            'selector': 'table.exchange-rate',
            'timeout': 15,
            'chromium_executable_path': '/invalid/path/chromium',
        }

        with patch.dict(
            'sys.modules',
            {
                'playwright': fake['package'],
                'playwright.sync_api': fake['sync_api'],
            },
        ), patch('os.path.isfile', return_value=False), patch('os.access', return_value=False):
            png_bytes, _token = self.mailer._capture_rate_table_png(settings)

        self.assertEqual(png_bytes, b'captured-png')
        _args, kwargs = fake['chromium'].launch.call_args
        self.assertNotIn('executable_path', kwargs)
        self.assertEqual(kwargs.get('headless'), True)

    def test_send_weekly_rate_email_creates_mail_and_updates_status(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param('autoinfo_currency_rate_bot.use_default_important_currencies', 'True')
        self.icp.set_param('autoinfo_currency_rate_bot.currency_list_override', '')

        fake_source = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'pdf_bytes': b'%PDF-test',
        }
        fake_normalized = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'rate_date': '2025-04-17',
            'rows': [
                {
                    'currency_code': 'USD',
                    'currency_name': 'United States',
                    'unit': 1,
                    'buying_sight_bill': 32.9675,
                    'buying_transfer': 33.0618,
                    'average_selling_rate': 33.3900,
                },
            ],
        }

        with patch.object(
            type(self.mailer),
            '_fetch_pdf_source',
            return_value=fake_source,
        ), patch.object(
            type(self.mailer),
            '_extract_text_from_pdf',
            return_value='stub pdf text',
            create=True,
        ), patch.object(
            type(self.mailer),
            '_parse_pdf_text_to_rates',
            return_value=fake_normalized,
        ):
            mail = self.mailer.send_weekly_rate_email()

        self.assertTrue(mail)
        self.assertEqual(mail.email_to, 'boss@example.com')
        self.assertIn('BOT Exchange Rate - 2025-04-17', mail.subject)
        self.assertIn('USD', mail.body_html)
        self.assertEqual(
            self.icp.get_param('autoinfo_currency_rate_bot.last_error', default=''),
            '',
        )
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_fetch_at'))
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_capture_at'))
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_send_at'))

    def test_send_weekly_rate_email_stores_error_when_pdf_fetch_fails(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')

        with patch.object(
            type(self.mailer),
            '_fetch_pdf_source',
            side_effect=UserError('pdf fetch failed'),
        ):
            with self.assertRaises(UserError):
                self.mailer.send_weekly_rate_email()

        self.assertEqual(
            self.icp.get_param('autoinfo_currency_rate_bot.last_error'),
            'pdf fetch failed',
        )

    def test_set_status_updates_existing_keys_without_using_set_param(self):
        self.icp.set_param('autoinfo_currency_rate_bot.last_fetch_at', '2025-04-17 07:30:00')

        with patch.object(
            type(self.icp),
            'set_param',
            side_effect=AssertionError('set_param should not be used for status updates'),
        ):
            self.mailer._set_status(last_fetch_at='2025-04-18 08:45:00')

        self.assertEqual(
            self.icp.get_param('autoinfo_currency_rate_bot.last_fetch_at'),
            '2025-04-18 08:45:00',
        )

    def test_send_weekly_rate_email_keeps_original_error_when_local_status_write_would_fail(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')

        with patch.object(
            type(self.mailer),
            '_fetch_pdf_source',
            side_effect=UserError('pdf fetch failed'),
        ), patch.object(
            type(self.mailer),
            '_set_status',
            side_effect=AssertionError('local status write should be skipped in error path'),
        ) as mocked_local_status, patch.object(
            type(self.mailer),
            '_set_status_in_new_cursor',
            return_value=None,
        ) as mocked_new_cursor_status:
            with self.assertRaisesRegex(UserError, 'pdf fetch failed'):
                self.mailer.send_weekly_rate_email()

        mocked_local_status.assert_not_called()
        mocked_new_cursor_status.assert_called_once_with(last_error='pdf fetch failed')

    def test_send_weekly_rate_email_uses_pdf_html_flow(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param('autoinfo_currency_rate_bot.use_default_important_currencies', 'True')
        fake_source = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'pdf_bytes': b'%PDF',
        }
        fake_normalized = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'rate_date': '2025-04-17',
            'rows': [
                {
                    'currency_code': 'USD',
                    'currency_name': 'United States',
                    'unit': 1,
                    'buying_sight_bill': 32.9675,
                    'buying_transfer': 33.0618,
                    'average_selling_rate': 33.3900,
                },
            ],
        }

        with patch.object(type(self.mailer), '_fetch_pdf_source', return_value=fake_source), patch.object(
            type(self.mailer),
            '_extract_text_from_pdf',
            return_value='stub pdf text',
            create=True,
        ), patch.object(type(self.mailer), '_parse_pdf_text_to_rates', return_value=fake_normalized):
            mail = self.mailer.send_weekly_rate_email()

        self.assertTrue(mail)
        self.assertIn('USD', mail.body_html)
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_fetch_at'))
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_send_at'))

    def test_send_weekly_rate_email_uses_pdf_html_flow_with_broken_pdf_layout(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param('autoinfo_currency_rate_bot.use_default_important_currencies', 'True')
        self.icp.set_param('autoinfo_currency_rate_bot.currency_list_override', 'USD')

        fake_source = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'pdf_bytes': b'%PDF',
        }
        broken_layout_text = '''
Foreign Exchange Rates as of 17 April 2025
UNITED STATES
USD
32.9675 33.0618 33.3900
'''

        with patch.object(type(self.mailer), '_fetch_pdf_source', return_value=fake_source), patch.object(
            type(self.mailer),
            '_extract_text_from_pdf',
            return_value=broken_layout_text,
            create=True,
        ):
            mail = self.mailer.send_weekly_rate_email()

        self.assertTrue(mail)
        self.assertIn('USD', mail.body_html)
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_fetch_at'))
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_send_at'))

    def test_send_weekly_rate_email_pdf_flow_attaches_original_pdf(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param('autoinfo_currency_rate_bot.use_default_important_currencies', 'True')
        self.icp.set_param('autoinfo_currency_rate_bot.currency_list_override', '')

        fake_source = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'pdf_bytes': b'%PDF-test',
        }
        fake_normalized = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'rate_date': '2025-04-17',
            'rows': [
                {
                    'currency_code': 'USD',
                    'currency_name': 'United States',
                    'unit': 1,
                    'buying_sight_bill': 32.9675,
                    'buying_transfer': 33.0618,
                    'average_selling_rate': 33.3900,
                },
            ],
        }

        with patch.object(
            type(self.mailer),
            '_fetch_pdf_source',
            return_value=fake_source,
        ), patch.object(
            type(self.mailer),
            '_extract_text_from_pdf',
            return_value='stub pdf text',
            create=True,
        ), patch.object(
            type(self.mailer),
            '_parse_pdf_text_to_rates',
            return_value=fake_normalized,
        ):
            mail = self.mailer.send_weekly_rate_email()

        self.assertTrue(mail)
        self.assertIn('USD', mail.body_html)
        self.assertTrue(mail.attachment_ids)
        self.assertTrue(mail.attachment_ids[0].name.startswith('bot-exchange-rate-'))
        self.assertEqual(mail.attachment_ids[0].mimetype, 'application/pdf')
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_fetch_at'))
        self.assertTrue(self.icp.get_param('autoinfo_currency_rate_bot.last_send_at'))

    def test_set_values_updates_mail_cron_for_one_time_mode(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'one_time',
            'autoinfo_bot_mail_schedule_start_at': '2026-07-14 08:30:00',
        })

        settings.set_values()

        cron = self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')
        self.assertEqual(cron.numbercall, 1)
        self.assertEqual(cron.interval_number, 1)
        self.assertEqual(cron.interval_type, 'days')
        self.assertEqual(fields.Datetime.to_string(cron.nextcall), '2026-07-14 08:30:00')
        self.assertTrue(cron.active)

    def test_set_values_updates_mail_cron_for_repeat_weekly_mode(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'repeat',
            'autoinfo_bot_mail_schedule_start_at': '2026-07-13 08:30:00',
            'autoinfo_bot_mail_repeat_every': 2,
            'autoinfo_bot_mail_repeat_unit': 'weeks',
            'autoinfo_bot_mail_repeat_weekday': '4',
        })

        settings.set_values()

        cron = self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')
        self.assertEqual(cron.numbercall, -1)
        self.assertEqual(cron.interval_number, 2)
        self.assertEqual(cron.interval_type, 'weeks')
        self.assertEqual(fields.Datetime.to_string(cron.nextcall), '2026-07-17 08:30:00')
        self.assertTrue(cron.active)

    def test_set_values_uses_default_start_datetime_when_missing(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'one_time',
        })
        expected_start = fields.Datetime.to_datetime('2026-07-14 09:45:00')

        with patch.object(
            type(settings),
            '_autoinfo_default_mail_schedule_start_at',
            return_value=expected_start,
        ):
            settings.set_values()

        cron = self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')
        self.assertEqual(settings.autoinfo_bot_mail_schedule_start_at, expected_start)
        self.assertEqual(fields.Datetime.to_string(cron.nextcall), '2026-07-14 09:45:00')

    def test_set_values_rejects_non_positive_repeat_every(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'repeat',
            'autoinfo_bot_mail_schedule_start_at': '2026-07-14 08:30:00',
            'autoinfo_bot_mail_repeat_every': 0,
            'autoinfo_bot_mail_repeat_unit': 'days',
        })

        with self.assertRaisesRegex(UserError, 'Mail repeat value must be at least 1.'):
            settings.set_values()

    def test_set_values_rejects_missing_weekday_for_weekly_repeat(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'repeat',
            'autoinfo_bot_mail_schedule_start_at': '2026-07-14 08:30:00',
            'autoinfo_bot_mail_repeat_every': 1,
            'autoinfo_bot_mail_repeat_unit': 'weeks',
            'autoinfo_bot_mail_repeat_weekday': False,
        })

        with self.assertRaisesRegex(UserError, 'Mail repeat weekday is required for weekly schedule.'):
            settings.set_values()

    def test_set_values_rejects_end_before_start(self):
        settings = self.env['res.config.settings'].create({
            'autoinfo_bot_mail_schedule_mode': 'repeat',
            'autoinfo_bot_mail_schedule_start_at': '2026-07-14 08:30:00',
            'autoinfo_bot_mail_schedule_end_at': '2026-07-14 08:00:00',
            'autoinfo_bot_mail_repeat_every': 1,
            'autoinfo_bot_mail_repeat_unit': 'days',
        })

        with self.assertRaisesRegex(UserError, 'Mail schedule end time must be later than start time.'):
            settings.set_values()

    def test_cron_send_weekly_rate_email_calls_mailer(self):
        settings_model = self.env['res.config.settings']

        with patch.object(type(self.mailer), 'send_weekly_rate_email', return_value=True) as mocked:
            result = settings_model.cron_send_weekly_rate_email()

        self.assertTrue(result)
        mocked.assert_called_once_with()

    def test_cron_send_weekly_rate_email_disables_expired_schedule(self):
        self.icp.set_param('autoinfo_currency_rate_bot.mail_schedule_mode', 'repeat')
        self.icp.set_param(
            'autoinfo_currency_rate_bot.mail_schedule_start_at',
            '2026-07-14 08:30:00',
        )
        self.icp.set_param(
            'autoinfo_currency_rate_bot.mail_schedule_end_at',
            '2026-07-14 09:00:00',
        )
        cron = self.env.ref('autoinfo_currency_rate_bot.ir_cron_bot_weekly_rate_mail')
        cron.write({'active': True})

        with patch('odoo.fields.Datetime.now', return_value=datetime(2026, 7, 15, 9, 0, 0)):
            result = self.env['res.config.settings'].cron_send_weekly_rate_email()

        self.assertTrue(result)
        self.assertFalse(cron.active)

    def test_send_weekly_rate_email_still_ignores_schedule_for_manual_send(self):
        self.icp.set_param('autoinfo_currency_rate_bot.recipient_emails', 'boss@example.com')
        self.icp.set_param('autoinfo_currency_rate_bot.mail_schedule_mode', 'one_time')
        self.icp.set_param(
            'autoinfo_currency_rate_bot.mail_schedule_start_at',
            '2099-07-14 08:30:00',
        )
        fake_source = {
            'source_url': 'https://www.thaifxrates.net/ER_PDF_EN.pdf',
            'pdf_bytes': b'%PDF',
        }
        fake_normalized = {
            'rate_date': '2025-04-17',
            'rows': [
                {
                    'currency_code': 'USD',
                    'currency_name': 'United States',
                    'unit': 1,
                    'buying_sight_bill': 32.9675,
                    'buying_transfer': 33.0618,
                    'average_selling_rate': 33.3900,
                },
            ],
        }

        with patch.object(
            type(self.mailer),
            '_fetch_pdf_source',
            return_value=fake_source,
        ), patch.object(
            type(self.mailer),
            '_extract_text_from_pdf',
            return_value='stub pdf text',
            create=True,
        ), patch.object(
            type(self.mailer),
            '_parse_pdf_text_to_rates',
            return_value=fake_normalized,
        ):
            mail = self.mailer.send_weekly_rate_email()

        self.assertTrue(mail)
