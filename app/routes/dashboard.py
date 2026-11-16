import calendar
from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func
from app.models import FinancialYear, Voucher, Customer, Supplier
from app.services.accounting_service import AccountingService
from app.services.inventory_service import InventoryService
from app.services.report_period import report_period
from app.services.tenant_service import current_company

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    company = current_company()
    if not company:
        return render_template('dashboard/index.html', company=None)
    try:
        period = report_period(company.id, request.args)
    except ValueError as error:
        abort(400, description=str(error))
    from_date = period['from_date']
    to_date = period['to_date']

    voucher_query = Voucher.query.filter(
        Voucher.company_id == company.id,
        Voucher.date >= from_date,
        Voucher.date <= to_date,
    )
    if not current_user.is_admin:
        voucher_query = voucher_query.filter_by(created_by_id=current_user.id)
    total_sales_vouchers = voucher_query.filter_by(voucher_type='Sales', status='Posted').count()

    sales_query = Voucher.query.filter(
        Voucher.company_id == company.id,
        Voucher.voucher_type == 'Sales',
        Voucher.status == 'Posted',
        Voucher.date >= from_date,
        Voucher.date <= to_date,
    )
    if not current_user.is_admin:
        sales_query = sales_query.filter_by(created_by_id=current_user.id)
    sales_res = sales_query.with_entities(func.sum(Voucher.subtotal)).scalar()
    total_revenue = sales_res or 0

    # Total Receivables & Payables
    customers_count = Customer.query.filter_by(company_id=company.id, is_active=True).count()
    suppliers_count = Supplier.query.filter_by(company_id=company.id).count()

    # Recent Vouchers
    recent_query = Voucher.query.filter(
        Voucher.company_id == company.id,
        Voucher.status == 'Posted',
        Voucher.date >= from_date,
        Voucher.date <= to_date,
    )
    if not current_user.is_admin:
        recent_query = recent_query.filter_by(created_by_id=current_user.id)
    recent_vouchers = recent_query.order_by(Voucher.date.desc(), Voucher.id.desc()).limit(8).all()
    pnl = AccountingService.get_profit_and_loss(
        company.id, from_date=from_date, to_date=to_date
    ) if current_user.is_admin else None
    stock_summary = InventoryService.get_stock_summary(company.id, as_of_date=to_date) if current_user.is_admin else None
    years = FinancialYear.query.filter_by(company_id=company.id).order_by(
        FinancialYear.start_date.desc()
    ).all()
    sales_by_month = {}
    for voucher in Voucher.query.filter(
        Voucher.company_id == company.id,
        Voucher.voucher_type == 'Sales',
        Voucher.status == 'Posted',
        Voucher.date >= from_date,
        Voucher.date <= to_date,
        *([] if current_user.is_admin else [Voucher.created_by_id == current_user.id]),
    ).all():
        key = voucher.date.strftime('%Y-%m')
        sales_by_month[key] = sales_by_month.get(key, 0) + float(voucher.subtotal or 0)
    chart_months = []
    month = from_date.replace(day=1)
    while month <= to_date:
        key = month.strftime('%Y-%m')
        chart_months.append({
            'label': month.strftime('%b %y'),
            'amount': sales_by_month.get(key, 0),
            'date': key,
            'from_date': max(month, from_date).isoformat(),
            'to_date': min(
                month.replace(day=calendar.monthrange(month.year, month.month)[1]),
                to_date,
            ).isoformat(),
        })
        if month.month == 12:
            month = month.replace(year=month.year + 1, month=1)
        else:
            month = month.replace(month=month.month + 1)

    return render_template(
        'dashboard/index.html',
        company=company,
        total_sales_vouchers=total_sales_vouchers,
        total_revenue=total_revenue,
        customers_count=customers_count,
        suppliers_count=suppliers_count,
        recent_vouchers=recent_vouchers,
        pnl=pnl,
        stock_summary=stock_summary,
        financial_years=period['financial_years'],
        selected_financial_year=period['selected_financial_year'],
        from_date=from_date,
        to_date=to_date,
        chart_months=chart_months,
        max_sales_month=max((bucket['amount'] for bucket in chart_months), default=0),
    )
