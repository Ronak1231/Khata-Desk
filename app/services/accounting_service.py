from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from sqlalchemy import func
from app.extensions import db
from app.models.accounting import Voucher, VoucherLine, Ledger, AccountGroup, BillAllocation
from app.models.inventory import StockTransaction, StockItem
from app.models.audit import AuditLog
import uuid


class AccountingService:

    @staticmethod
    def validate_double_entry(lines):
        """
        Ensure SUM(debits) == SUM(credits) for a voucher.
        lines = list of dicts with 'debit' and 'credit'
        """
        total_debit = sum(Decimal(str(line.get('debit', 0))) for line in lines)
        total_credit = sum(Decimal(str(line.get('credit', 0))) for line in lines)

        diff = abs(total_debit - total_credit)
        if diff > Decimal('0.01'):  # Allow minor floating precision tolerance
            raise ValueError(f"Unbalanced Voucher: Total Debits (₹{total_debit}) != Total Credits (₹{total_credit}). Diff = ₹{diff}")
        return True

    @staticmethod
    def post_voucher(company_id, voucher_type, voucher_number, voucher_date, lines, party_ledger_id=None,
                     narration='', reference_no=None, reference_date=None, stock_lines=None, user_id=None,
                     custom_field_values=None):
        """
        Post a voucher atomically with double-entry validation.
        """
        AccountingService.validate_double_entry(lines)

        subtotal = Decimal('0.00')
        tax_amount = Decimal('0.00')
        cgst_amount = Decimal('0.00')
        sgst_amount = Decimal('0.00')
        igst_amount = Decimal('0.00')

        # Calculate totals from lines
        for l in lines:
            subtotal += Decimal(str(l.get('amount', 0)))
            cgst_amount += Decimal(str(l.get('cgst_amount', 0)))
            sgst_amount += Decimal(str(l.get('sgst_amount', 0)))
            igst_amount += Decimal(str(l.get('igst_amount', 0)))

        tax_amount = cgst_amount + sgst_amount + igst_amount
        raw_total = subtotal + tax_amount
        rounded_total = raw_total.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        round_off = rounded_total - raw_total

        # Generate unique invoice ID for bills
        unique_id = f"INV-{uuid.uuid4().hex[:12].upper()}"

        voucher = Voucher(
            company_id=company_id,
            voucher_type=voucher_type,
            voucher_number=voucher_number,
            date=voucher_date,
            reference_no=reference_no,
            reference_date=reference_date,
            narration=narration,
            party_ledger_id=party_ledger_id,
            subtotal=subtotal,
            tax_amount=tax_amount,
            cgst_amount=cgst_amount,
            sgst_amount=sgst_amount,
            igst_amount=igst_amount,
            round_off=round_off,
            total_amount=rounded_total,
            status='Posted',
            created_by_id=user_id,
            unique_invoice_id=unique_id
        )
        db.session.add(voucher)
        db.session.flush()
        if custom_field_values:
            from app.services.custom_field_service import add_custom_values
            add_custom_values(company_id, 'voucher', voucher.id, custom_field_values)

        for line_data in lines:
            line = VoucherLine(
                voucher_id=voucher.id,
                ledger_id=line_data['ledger_id'],
                debit=Decimal(str(line_data.get('debit', 0))),
                credit=Decimal(str(line_data.get('credit', 0))),
                narration=line_data.get('narration'),
                item_id=line_data.get('item_id'),
                quantity=Decimal(str(line_data.get('quantity', 0))),
                unit_id=line_data.get('unit_id'),
                rate=Decimal(str(line_data.get('rate', 0))),
                amount=Decimal(str(line_data.get('amount', 0))),
                discount_percent=Decimal(str(line_data.get('discount_percent', 0))),
                discount_amount=Decimal(str(line_data.get('discount_amount', 0))),
                hsn_sac=line_data.get('hsn_sac'),
                gst_rate=Decimal(str(line_data.get('gst_rate', 0))),
                cgst_rate=Decimal(str(line_data.get('cgst_rate', 0))),
                cgst_amount=Decimal(str(line_data.get('cgst_amount', 0))),
                sgst_rate=Decimal(str(line_data.get('sgst_rate', 0))),
                sgst_amount=Decimal(str(line_data.get('sgst_amount', 0))),
                igst_rate=Decimal(str(line_data.get('igst_rate', 0))),
                igst_amount=Decimal(str(line_data.get('igst_amount', 0)))
            )
            db.session.add(line)

        # Inventory stock movements
        if stock_lines:
            for s in stock_lines:
                stock_tx = StockTransaction(
                    company_id=company_id,
                    voucher_id=voucher.id,
                    item_id=s['item_id'],
                    warehouse_id=s.get('warehouse_id'),
                    date=voucher_date,
                    movement_type=s['movement_type'],  # 'IN' or 'OUT'
                    quantity=Decimal(str(s['quantity'])),
                    rate=Decimal(str(s['rate'])),
                    amount=Decimal(str(s['amount']))
                )
                db.session.add(stock_tx)

        # Audit Log
        audit = AuditLog(
            company_id=company_id,
            user_id=user_id,
            action='POST',
            entity_type='Voucher',
            entity_id=voucher.id,
            details=f"Posted {voucher_type} Voucher {voucher_number} for ₹{rounded_total}"
        )
        db.session.add(audit)
        db.session.commit()
        return voucher

    @staticmethod
    def get_ledger_balance(ledger_id, as_of_date=None):
        """Calculate closing balance of a ledger."""
        ledger = db.session.get(Ledger, ledger_id)
        if not ledger:
            return Decimal('0.00'), 'Dr'

        query = db.session.query(
            func.coalesce(func.sum(VoucherLine.debit), 0).label('total_debit'),
            func.coalesce(func.sum(VoucherLine.credit), 0).label('total_credit')
        ).join(Voucher).filter(
            VoucherLine.ledger_id == ledger_id,
            Voucher.status == 'Posted'
        )

        if as_of_date:
            query = query.filter(Voucher.date <= as_of_date)

        result = query.first()
        total_debit = Decimal(str(result.total_debit))
        total_credit = Decimal(str(result.total_credit))

        # Add opening balance
        op = Decimal(str(ledger.opening_balance or 0))
        if ledger.opening_type == 'Dr':
            total_debit += op
        else:
            total_credit += op

        diff = total_debit - total_credit
        if diff >= 0:
            return diff, 'Dr'
        else:
            return abs(diff), 'Cr'

    @staticmethod
    def get_trial_balance(company_id, from_date=None, to_date=None):
        """Generate Trial Balance report."""
        ledgers = Ledger.query.filter_by(company_id=company_id, is_active=True).all()
        report = []
        total_debit = Decimal('0.00')
        total_credit = Decimal('0.00')

        for l in ledgers:
            balance, dr_cr = AccountingService.get_ledger_balance(l.id, to_date)
            if balance > 0:
                debit_val = balance if dr_cr == 'Dr' else Decimal('0.00')
                credit_val = balance if dr_cr == 'Cr' else Decimal('0.00')
                total_debit += debit_val
                total_credit += credit_val
                report.append({
                    'ledger_id': l.id,
                    'ledger_name': l.name,
                    'group_name': l.group.name if l.group else '',
                    'nature': l.group.nature if l.group else '',
                    'debit': debit_val,
                    'credit': credit_val
                })

        return {
            'rows': report,
            'total_debit': total_debit,
            'total_credit': total_credit,
            'is_balanced': abs(total_debit - total_credit) <= Decimal('0.01')
        }

    @staticmethod
    def get_profit_and_loss(company_id, from_date=None, to_date=None):
        """Generate Profit & Loss Statement."""
        # Income groups vs Expense groups
        ledgers = Ledger.query.filter_by(company_id=company_id, is_active=True).all()
        incomes = []
        expenses = []
        total_income = Decimal('0.00')
        total_expense = Decimal('0.00')

        for l in ledgers:
            if not l.group:
                continue
            if from_date:
                period_query = db.session.query(
                    func.coalesce(func.sum(VoucherLine.debit), 0).label('total_debit'),
                    func.coalesce(func.sum(VoucherLine.credit), 0).label('total_credit'),
                ).join(Voucher).filter(
                    VoucherLine.ledger_id == l.id,
                    Voucher.company_id == company_id,
                    Voucher.status == 'Posted',
                    Voucher.date >= from_date,
                )
                if to_date:
                    period_query = period_query.filter(Voucher.date <= to_date)
                result = period_query.first()
                difference = Decimal(str(result.total_debit)) - Decimal(str(result.total_credit))
                balance = abs(difference)
                dr_cr = 'Dr' if difference >= 0 else 'Cr'
            else:
                balance, dr_cr = AccountingService.get_ledger_balance(l.id, to_date)
            if balance == 0:
                continue

            if l.group.nature == 'Income':
                # Credit balance is normal for Income
                amt = balance if dr_cr == 'Cr' else -balance
                total_income += amt
                incomes.append({'ledger': l.name, 'amount': amt})
            elif l.group.nature == 'Expense':
                # Debit balance is normal for Expense
                amt = balance if dr_cr == 'Dr' else -balance
                total_expense += amt
                expenses.append({'ledger': l.name, 'amount': amt})

        net_profit = total_income - total_expense

        return {
            'incomes': incomes,
            'total_income': total_income,
            'expenses': expenses,
            'total_expense': total_expense,
            'net_profit': net_profit
        }

    @staticmethod
    def get_day_book(company_id, selected_date=None, from_date=None, to_date=None):
        """Get Day Book transactions for a date or a bounded date range."""
        query = Voucher.query.filter_by(company_id=company_id, status='Posted')
        if selected_date:
            query = query.filter(Voucher.date == selected_date)
        else:
            if from_date:
                query = query.filter(Voucher.date >= from_date)
            if to_date:
                query = query.filter(Voucher.date <= to_date)
        return query.order_by(Voucher.date.desc(), Voucher.id.desc()).all()
