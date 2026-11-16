from datetime import date

from app.models import FinancialYear
from app.utils import get_financial_year_dates


def report_period(company_id, args):
    years = FinancialYear.query.filter_by(company_id=company_id).order_by(
        FinancialYear.start_date.desc()
    ).all()
    selected_id = args.get('financial_year')
    if selected_id:
        selected_year = next((year for year in years if str(year.id) == selected_id), None)
        if selected_year is None:
            raise ValueError('Choose a valid financial year for this company.')
    else:
        selected_year = next((year for year in years if year.is_active), None)

    if selected_year:
        default_start, default_end = selected_year.start_date, selected_year.end_date
        year_id = str(selected_year.id)
    else:
        default_start, default_end = get_financial_year_dates()
        year_id = ''

    today = date.today()
    default_end = min(default_end, today)
    start_text = args.get('from_date', '').strip()
    end_text = args.get('to_date', '').strip()
    try:
        start = date.fromisoformat(start_text) if start_text else default_start
        end = date.fromisoformat(end_text) if end_text else default_end
    except ValueError as error:
        raise ValueError('Enter valid start and end dates.') from error
    if start > end:
        raise ValueError('The start date must not be after the end date.')
    if selected_year and (start < selected_year.start_date or end > selected_year.end_date):
        raise ValueError('The date range must be within the selected financial year.')

    return {
        'from_date': start,
        'to_date': end,
        'financial_years': years,
        'selected_financial_year': year_id,
    }
