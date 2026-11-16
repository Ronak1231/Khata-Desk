from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required
from app.services.accounting_service import AccountingService
from app.services.inventory_service import InventoryService
from app.services.report_period import report_period
from app.services.tenant_service import current_company

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/trial-balance')
@login_required
def trial_balance():
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    period = _selected_period(company.id)
    tb_data = AccountingService.get_trial_balance(company.id, to_date=period['to_date'])
    return render_template('reports/trial_balance.html', company=company, tb=tb_data, **period)


@reports_bp.route('/profit-and-loss')
@login_required
def profit_and_loss():
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    period = _selected_period(company.id)
    pnl_data = AccountingService.get_profit_and_loss(
        company.id, from_date=period['from_date'], to_date=period['to_date']
    )
    return render_template(
        'reports/profit_and_loss.html',
        company=company,
        pnl=pnl_data,
        period_start=period['from_date'],
        period_end=period['to_date'],
        **period,
    )


@reports_bp.route('/day-book')
@login_required
def day_book():
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    period = _selected_period(company.id)
    vouchers = AccountingService.get_day_book(
        company.id, from_date=period['from_date'], to_date=period['to_date']
    )
    return render_template('reports/day_book.html', company=company, vouchers=vouchers, **period)


@reports_bp.route('/stock-summary')
@login_required
def stock_summary():
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    period = _selected_period(company.id)
    stock_data = InventoryService.get_stock_summary(company.id, as_of_date=period['to_date'])
    return render_template('reports/stock_summary.html', company=company, stock=stock_data, **period)


def _selected_period(company_id):
    try:
        return report_period(company_id, request.args)
    except ValueError as error:
        abort(400, description=str(error))
