from datetime import datetime, date
from decimal import Decimal
from app.extensions import db


class AccountGroup(db.Model):
    __tablename__ = 'account_groups'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('account_groups.id', ondelete='SET NULL'))
    nature = db.Column(db.String(20), nullable=False)  # Asset, Liability, Income, Expense, Equity
    is_system = db.Column(db.Boolean, default=False)

    children = db.relationship('AccountGroup', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    ledgers = db.relationship('Ledger', backref='group', lazy='dynamic')

    def __repr__(self):
        return f'<AccountGroup {self.name}>'


class Ledger(db.Model):
    __tablename__ = 'ledgers'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('account_groups.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    alias = db.Column(db.String(100))
    opening_balance = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    opening_type = db.Column(db.String(2), default='Dr')  # 'Dr' or 'Cr'
    address = db.Column(db.Text)
    state = db.Column(db.String(100))
    state_code = db.Column(db.String(10))
    gstin = db.Column(db.String(15))
    pan = db.Column(db.String(10))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    maintain_billwise = db.Column(db.Boolean, default=True)
    credit_days = db.Column(db.Integer, default=30)
    credit_limit = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    bank_account_no = db.Column(db.String(50))
    bank_ifsc = db.Column(db.String(20))
    bank_name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    is_system = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Ledger {self.name}>'


class VoucherType(db.Model):
    __tablename__ = 'voucher_types'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)  # Sales, Purchase, Payment, Receipt, Contra, Journal, Credit Note, Debit Note
    prefix = db.Column(db.String(10))
    next_number = db.Column(db.Integer, default=1)
    is_system = db.Column(db.Boolean, default=True)


class Voucher(db.Model):
    __tablename__ = 'vouchers'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    voucher_type = db.Column(db.String(50), nullable=False)  # Sales, Purchase, Payment, Receipt, Contra, Journal, Credit Note, Debit Note
    voucher_number = db.Column(db.String(50), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    reference_no = db.Column(db.String(50))
    reference_date = db.Column(db.Date)
    narration = db.Column(db.Text)

    # Party reference (if applicable)
    party_ledger_id = db.Column(db.Integer, db.ForeignKey('ledgers.id'))
    party_ledger = db.relationship('Ledger', foreign_keys=[party_ledger_id])

    # Totals
    subtotal = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    tax_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    cgst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    sgst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    igst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    round_off = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    total_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))

    # Metadata
    status = db.Column(db.String(20), default='Posted')  # Draft, Posted, Cancelled
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # E-Invoice / Unique identifiers
    unique_invoice_id = db.Column(db.String(64), unique=True, nullable=True)

    lines = db.relationship('VoucherLine', backref='voucher', cascade='all, delete-orphan')
    stock_transactions = db.relationship('StockTransaction', backref='voucher', cascade='all, delete-orphan')
    bill_allocations = db.relationship('BillAllocation', backref='voucher', cascade='all, delete-orphan')
    creator = db.relationship('User', foreign_keys=[created_by_id])

    def __repr__(self):
        return f'<Voucher {self.voucher_number} ({self.voucher_type})>'


class VoucherLine(db.Model):
    __tablename__ = 'voucher_lines'

    id = db.Column(db.Integer, primary_key=True)
    voucher_id = db.Column(db.Integer, db.ForeignKey('vouchers.id', ondelete='CASCADE'), nullable=False)
    ledger_id = db.Column(db.Integer, db.ForeignKey('ledgers.id'), nullable=False)
    debit = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    credit = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    narration = db.Column(db.String(255))

    # Additional line info for invoice items
    item_id = db.Column(db.Integer, db.ForeignKey('stock_items.id'))
    quantity = db.Column(db.Numeric(18, 3), default=Decimal('0.000'))
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    rate = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    discount_percent = db.Column(db.Numeric(5, 2), default=Decimal('0.00'))
    discount_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    hsn_sac = db.Column(db.String(20))

    # Tax details
    gst_rate = db.Column(db.Numeric(5, 2), default=Decimal('0.00'))
    cgst_rate = db.Column(db.Numeric(5, 2), default=Decimal('0.00'))
    cgst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    sgst_rate = db.Column(db.Numeric(5, 2), default=Decimal('0.00'))
    sgst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    igst_rate = db.Column(db.Numeric(5, 2), default=Decimal('0.00'))
    igst_amount = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))

    ledger = db.relationship('Ledger')
    item = db.relationship('StockItem')
    unit = db.relationship('Unit')


class BillAllocation(db.Model):
    __tablename__ = 'bill_allocations'

    id = db.Column(db.Integer, primary_key=True)
    voucher_id = db.Column(db.Integer, db.ForeignKey('vouchers.id', ondelete='CASCADE'), nullable=False)
    ledger_id = db.Column(db.Integer, db.ForeignKey('ledgers.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # New Ref, Agst Ref, Advance, On Account
    ref_name = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Numeric(18, 2), nullable=False)
    dr_cr = db.Column(db.String(2), default='Dr')  # 'Dr' or 'Cr'
    due_date = db.Column(db.Date)
