import datetime

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


_AUTOINFO_MINI_BAR_PARAM = 'autoinfo_currency_rate_bot.enable_mini_bar'
_AUTOINFO_MINI_BAR_GROUP = 'autoinfo_currency_rate_bot.group_currency_rate_bar_viewer'


def _autoinfo_cutoff_date(date_value):
    date_value = fields.Date.to_date(date_value)
    if not date_value:
        return None
    tz = pytz.timezone('Asia/Bangkok')
    now_local = datetime.datetime.now(tz)
    if date_value == now_local.date() and now_local.time() < datetime.time(18, 0, 0):
        return date_value - datetime.timedelta(days=1)
    return date_value


def _autoinfo_mini_bar_enabled(env):
    value = env['ir.config_parameter'].sudo().get_param(_AUTOINFO_MINI_BAR_PARAM, 'True')
    return str(value).lower() in ('1', 'true', 'yes', 'on')


def _autoinfo_user_has_bar_access(env):
    return env.user.has_group(_AUTOINFO_MINI_BAR_GROUP)


def _autoinfo_assert_bar_access(env):
    if not _autoinfo_user_has_bar_access(env):
        raise AccessError(_('You are not allowed to view or refresh the currency rate mini bar.'))
    if not _autoinfo_mini_bar_enabled(env):
        raise AccessError(_('The currency rate mini bar is disabled by the administrator.'))


def _autoinfo_pick_foreign_currency(currencies, company_currency):
    currencies = currencies.filtered(lambda c: c and c != company_currency)
    return currencies[:1]


def _autoinfo_has_exchange_rate(record):
    return 'exchange_rate' in record._fields and bool(record.exchange_rate)


def _autoinfo_record_currency(record):
    return 'currency_id' in record._fields and record.currency_id or False


def _autoinfo_exchange_rate_is_meaningful(record, currency):
    if not _autoinfo_has_exchange_rate(record):
        return False
    company_currency = record.company_id.currency_id if record.company_id else record.env.company.currency_id
    record_currency = _autoinfo_record_currency(record)
    if currency and currency != company_currency and record_currency == company_currency and abs(record.exchange_rate - 1.0) < 1e-9:
        return False
    return True


def _autoinfo_record_date(record):
    if record._name == 'account.move':
        return _autoinfo_cutoff_date(record.invoice_date or record.date or fields.Date.context_today(record))
    if record._name == 'account.payment':
        return _autoinfo_cutoff_date(record.date or fields.Date.context_today(record))
    if record._name in ('sale.order', 'purchase.order'):
        date_value = fields.Datetime.to_datetime(record.date_order)
        return _autoinfo_cutoff_date(date_value.date() if date_value else fields.Date.context_today(record))
    return _autoinfo_cutoff_date(fields.Date.context_today(record))


def _autoinfo_move_source_currency(move):
    company_currency = move.company_id.currency_id
    sale_currency = _autoinfo_pick_foreign_currency(
        move.line_ids.mapped('sale_line_ids.order_id.currency_id'),
        company_currency,
    )
    if sale_currency:
        return sale_currency
    purchase_currency = _autoinfo_pick_foreign_currency(
        move.line_ids.mapped('purchase_line_id.order_id.currency_id'),
        company_currency,
    )
    if purchase_currency:
        return purchase_currency
    return _autoinfo_pick_foreign_currency(move.currency_id, company_currency)


def _autoinfo_payment_source_currency(payment):
    company_currency = payment.company_id.currency_id
    invoices = payment.reconciled_invoice_ids | payment.reconciled_bill_ids
    sale_currency = _autoinfo_pick_foreign_currency(
        invoices.mapped('line_ids.sale_line_ids.order_id.currency_id'),
        company_currency,
    )
    if sale_currency:
        return sale_currency
    purchase_currency = _autoinfo_pick_foreign_currency(
        invoices.mapped('line_ids.purchase_line_id.order_id.currency_id'),
        company_currency,
    )
    if purchase_currency:
        return purchase_currency
    invoice_currency = _autoinfo_pick_foreign_currency(invoices.mapped('currency_id'), company_currency)
    if invoice_currency:
        return invoice_currency
    return _autoinfo_pick_foreign_currency(payment.currency_id, company_currency)


def _autoinfo_related_source_moves(env, moves):
    if not moves:
        return env['account.move']
    sale_orders = moves.mapped('line_ids.sale_line_ids.order_id')
    purchase_orders = moves.mapped('line_ids.purchase_line_id.order_id')
    return moves | sale_orders.invoice_ids | purchase_orders.invoice_ids


def _autoinfo_related_payments(env, moves):
    if not moves:
        return env['account.payment']
    partials = env['account.partial.reconcile'].search(
        ['|', ('debit_move_id.move_id', 'in', moves.ids), ('credit_move_id.move_id', 'in', moves.ids)]
    )
    counterpart_moves = (partials.debit_move_id.move_id | partials.credit_move_id.move_id) - moves
    if not counterpart_moves:
        return env['account.payment']
    return env['account.payment'].search([('move_id', 'in', counterpart_moves.ids)])


def _autoinfo_latest_accounting_rate(candidates, currency_getter):
    latest = False
    for record in candidates:
        currency = currency_getter(record)
        if not currency or not _autoinfo_exchange_rate_is_meaningful(record, currency):
            continue
        write_dt = fields.Datetime.to_datetime(record.write_date or record.create_date) or fields.Datetime.now()
        candidate = (
            write_dt,
            record.id,
            {
                'currency': currency,
                'rate': record.exchange_rate,
                'rate_date': _autoinfo_record_date(record),
            },
        )
        if not latest or candidate[:2] > latest[:2]:
            latest = candidate
    return latest and latest[2] or False


def _autoinfo_fallback_rate(record, currency):
    if not currency:
        return False
    rate_date = _autoinfo_record_date(record)
    if not rate_date:
        return False
    if _autoinfo_exchange_rate_is_meaningful(record, currency):
        return {
            'currency': currency,
            'rate': record.exchange_rate,
            'rate_date': rate_date,
        }
    company = record.company_id or record.env.company
    return {
        'currency': currency,
        'rate': record.env['res.currency']._get_conversion_rate(currency, company.currency_id, company, rate_date),
        'rate_date': rate_date,
    }


def _autoinfo_apply_currency_bar(records, accounting_resolver, fallback_currency_getter):
    enabled = _autoinfo_mini_bar_enabled(records.env) and _autoinfo_user_has_bar_access(records.env)
    for rec in records:
        resolved = accounting_resolver(rec) or _autoinfo_fallback_rate(rec, fallback_currency_getter(rec))
        if not enabled or not resolved:
            rec.autoinfo_currency_bar_show = False
            rec.autoinfo_currency_bar_currency_id = False
            rec.autoinfo_currency_bar_rate_date = False
            rec.autoinfo_currency_bar_rate = 0.0
            continue
        rec.autoinfo_currency_bar_show = True
        rec.autoinfo_currency_bar_currency_id = resolved['currency']
        rec.autoinfo_currency_bar_rate_date = resolved['rate_date']
        rec.autoinfo_currency_bar_rate = resolved['rate']


def _autoinfo_move_accounting_rate(move):
    related_moves = _autoinfo_related_source_moves(move.env, move)
    payments = _autoinfo_related_payments(move.env, related_moves)
    return _autoinfo_latest_accounting_rate(
        list(related_moves) + list(payments),
        lambda rec: _autoinfo_move_source_currency(rec) if rec._name == 'account.move' else _autoinfo_payment_source_currency(rec),
    )


def _autoinfo_payment_accounting_rate(payment):
    invoices = payment.reconciled_invoice_ids | payment.reconciled_bill_ids
    related_moves = _autoinfo_related_source_moves(payment.env, invoices)
    payments = _autoinfo_related_payments(payment.env, related_moves)
    candidates = [payment] + list(related_moves) + list(payments)
    return _autoinfo_latest_accounting_rate(
        candidates,
        lambda rec: _autoinfo_move_source_currency(rec) if rec._name == 'account.move' else _autoinfo_payment_source_currency(rec),
    )


def _autoinfo_sale_order_accounting_rate(order):
    related_moves = _autoinfo_related_source_moves(order.env, order.invoice_ids)
    payments = _autoinfo_related_payments(order.env, related_moves)
    return _autoinfo_latest_accounting_rate(
        list(related_moves) + list(payments),
        lambda rec: _autoinfo_move_source_currency(rec) if rec._name == 'account.move' else _autoinfo_payment_source_currency(rec),
    )


def _autoinfo_purchase_order_accounting_rate(order):
    related_moves = _autoinfo_related_source_moves(order.env, order.invoice_ids)
    payments = _autoinfo_related_payments(order.env, related_moves)
    return _autoinfo_latest_accounting_rate(
        list(related_moves) + list(payments),
        lambda rec: _autoinfo_move_source_currency(rec) if rec._name == 'account.move' else _autoinfo_payment_source_currency(rec),
    )


class AccountMove(models.Model):
    _inherit = 'account.move'

    autoinfo_currency_bar_show = fields.Boolean(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_currency_id = fields.Many2one('res.currency', compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate_date = fields.Date(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate = fields.Float(compute='_compute_autoinfo_currency_bar', digits=(16, 6))
    autoinfo_currency_bar_last_update = fields.Datetime(related='company_id.autoinfo_currency_rate_last_update')

    def action_refresh_currency_rates(self):
        _autoinfo_assert_bar_access(self.env)
        for rec in self:
            self.env['res.currency.rate']._bot_update_rates_for_company(rec.company_id, force=True)
        return True

    @api.depends(
        'currency_id',
        'company_id',
        'date',
        'invoice_date',
        'exchange_rate',
        'write_date',
        'line_ids.sale_line_ids',
        'line_ids.sale_line_ids.order_id.currency_id',
        'line_ids.sale_line_ids.order_id.invoice_ids.exchange_rate',
        'line_ids.sale_line_ids.order_id.invoice_ids.write_date',
        'line_ids.purchase_line_id',
        'line_ids.purchase_line_id.order_id.currency_id',
        'line_ids.purchase_line_id.order_id.invoice_ids.exchange_rate',
        'line_ids.purchase_line_id.order_id.invoice_ids.write_date',
    )
    def _compute_autoinfo_currency_bar(self):
        _autoinfo_apply_currency_bar(
            self,
            _autoinfo_move_accounting_rate,
            _autoinfo_move_source_currency,
        )


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    autoinfo_currency_bar_show = fields.Boolean(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_currency_id = fields.Many2one('res.currency', compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate_date = fields.Date(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate = fields.Float(compute='_compute_autoinfo_currency_bar', digits=(16, 6))
    autoinfo_currency_bar_last_update = fields.Datetime(related='company_id.autoinfo_currency_rate_last_update')

    def action_refresh_currency_rates(self):
        _autoinfo_assert_bar_access(self.env)
        for rec in self:
            self.env['res.currency.rate']._bot_update_rates_for_company(rec.company_id, force=True)
        return True

    @api.depends(
        'currency_id',
        'company_id',
        'date',
        'exchange_rate',
        'write_date',
        'reconciled_invoice_ids',
        'reconciled_invoice_ids.exchange_rate',
        'reconciled_invoice_ids.write_date',
        'reconciled_invoice_ids.line_ids.sale_line_ids',
        'reconciled_invoice_ids.line_ids.sale_line_ids.order_id.currency_id',
        'reconciled_bill_ids',
        'reconciled_bill_ids.exchange_rate',
        'reconciled_bill_ids.write_date',
        'reconciled_bill_ids.line_ids.sale_line_ids',
        'reconciled_bill_ids.line_ids.sale_line_ids.order_id.currency_id',
        'reconciled_invoice_ids.line_ids.purchase_line_id.order_id.currency_id',
        'reconciled_bill_ids.line_ids.purchase_line_id.order_id.currency_id',
    )
    def _compute_autoinfo_currency_bar(self):
        _autoinfo_apply_currency_bar(
            self,
            _autoinfo_payment_accounting_rate,
            _autoinfo_payment_source_currency,
        )


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    autoinfo_currency_bar_show = fields.Boolean(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_currency_id = fields.Many2one('res.currency', compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate_date = fields.Date(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate = fields.Float(compute='_compute_autoinfo_currency_bar', digits=(16, 6))
    autoinfo_currency_bar_last_update = fields.Datetime(related='company_id.autoinfo_currency_rate_last_update')

    def action_refresh_currency_rates(self):
        _autoinfo_assert_bar_access(self.env)
        for rec in self:
            self.env['res.currency.rate']._bot_update_rates_for_company(rec.company_id, force=True)
        return True

    @api.depends(
        'currency_id',
        'company_id',
        'date_order',
        'exchange_rate',
        'invoice_ids',
        'invoice_ids.exchange_rate',
        'invoice_ids.write_date',
    )
    def _compute_autoinfo_currency_bar(self):
        _autoinfo_apply_currency_bar(
            self,
            _autoinfo_sale_order_accounting_rate,
            lambda rec: _autoinfo_pick_foreign_currency(rec.currency_id, rec.company_id.currency_id),
        )


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    autoinfo_currency_bar_show = fields.Boolean(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_currency_id = fields.Many2one('res.currency', compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate_date = fields.Date(compute='_compute_autoinfo_currency_bar')
    autoinfo_currency_bar_rate = fields.Float(compute='_compute_autoinfo_currency_bar', digits=(16, 6))
    autoinfo_currency_bar_last_update = fields.Datetime(related='company_id.autoinfo_currency_rate_last_update')

    def action_refresh_currency_rates(self):
        _autoinfo_assert_bar_access(self.env)
        for rec in self:
            self.env['res.currency.rate']._bot_update_rates_for_company(rec.company_id, force=True)
        return True

    @api.depends(
        'currency_id',
        'company_id',
        'date_order',
        'exchange_rate',
        'invoice_ids',
        'invoice_ids.exchange_rate',
        'invoice_ids.write_date',
    )
    def _compute_autoinfo_currency_bar(self):
        _autoinfo_apply_currency_bar(
            self,
            _autoinfo_purchase_order_accounting_rate,
            lambda rec: _autoinfo_pick_foreign_currency(rec.currency_id, rec.company_id.currency_id),
        )
