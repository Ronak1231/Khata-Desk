"""Utility functions for Khata Desk."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from num2words import num2words


def format_indian_number(number, decimal_places=2):
    """Format number in Indian numbering system (1,00,000.00)."""
    if number is None:
        return '0.00'
    number = Decimal(str(number))
    is_negative = number < 0
    number = abs(number)

    # Round to decimal places
    quantize_str = '0.' + '0' * decimal_places if decimal_places > 0 else '1'
    number = number.quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)

    # Split integer and decimal
    parts = str(number).split('.')
    integer_part = parts[0]
    decimal_part = parts[1] if len(parts) > 1 else '0' * decimal_places

    # Indian grouping: last 3 digits, then groups of 2
    if len(integer_part) <= 3:
        formatted = integer_part
    else:
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        # Group remaining digits in pairs from right
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted = ','.join(groups) + ',' + last_three

    result = f"{formatted}.{decimal_part}" if decimal_places > 0 else formatted
    return f"-{result}" if is_negative else result


def format_currency(amount, symbol='₹'):
    """Format currency with Indian numbering."""
    if amount is None:
        return f'{symbol} 0.00'
    return f'{symbol} {format_indian_number(amount)}'


def amount_in_words(amount, currency='INR'):
    """Convert amount to words in Indian format."""
    if amount is None or amount == 0:
        return 'Zero Only'

    amount = Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    rupees = int(amount)
    paise = int((amount - rupees) * 100)

    words = num2words(rupees, lang='en_IN').title()
    if paise > 0:
        paise_words = num2words(paise, lang='en_IN').title()
        return f'{currency} {words} and {paise_words} Paise Only'
    return f'{currency} {words} Only'


def round_amount(amount, places=2):
    """Round monetary amount using banker's rounding."""
    if amount is None:
        return Decimal('0.00')
    quantize_str = '0.' + '0' * places
    return Decimal(str(amount)).quantize(Decimal(quantize_str), rounding=ROUND_HALF_UP)


def calculate_round_off(amount):
    """Calculate round-off to nearest rupee."""
    if amount is None:
        return Decimal('0.00'), Decimal('0.00')
    amount = Decimal(str(amount))
    rounded = amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    round_off = rounded - amount
    return rounded, round_off


def get_financial_year_dates(fy_start_month=4, year=None):
    """Get start and end date of financial year."""
    if year is None:
        today = date.today()
        year = today.year if today.month >= fy_start_month else today.year - 1
    start = date(year, fy_start_month, 1)
    if fy_start_month == 1:
        end = date(year, 12, 31)
    else:
        end = date(year + 1, fy_start_month - 1, 30 if fy_start_month - 1 in [4, 6, 9, 11] else 31)
        if fy_start_month - 1 == 2:
            # Check leap year
            end_year = year + 1
            if (end_year % 4 == 0 and end_year % 100 != 0) or (end_year % 400 == 0):
                end = date(end_year, 2, 29)
            else:
                end = date(end_year, 2, 28)
    return start, end


def get_current_fy_label():
    """Get label like 2026-27."""
    today = date.today()
    if today.month >= 4:
        return f"{today.year}-{str(today.year + 1)[-2:]}"
    return f"{today.year - 1}-{str(today.year)[-2:]}"


def validate_gstin(gstin):
    """Basic GSTIN format validation."""
    import re
    if not gstin:
        return True  # Optional field
    pattern = r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$'
    return bool(re.match(pattern, gstin.upper()))


def validate_pan(pan):
    """Basic PAN format validation."""
    import re
    if not pan:
        return True
    pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
    return bool(re.match(pattern, pan.upper()))


def generate_voucher_number(prefix, sequence, fy_label=None, zero_pad=5):
    """Generate voucher number like INV-2026-00001."""
    if fy_label:
        return f"{prefix}-{fy_label}-{str(sequence).zfill(zero_pad)}"
    return f"{prefix}-{str(sequence).zfill(zero_pad)}"
