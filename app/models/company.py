from datetime import datetime, date
from app.extensions import db


class Company(db.Model):
    __tablename__ = 'companies'

    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, unique=True, nullable=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    mailing_name = db.Column(db.String(150))
    address = db.Column(db.Text)
    state = db.Column(db.String(100), default='Maharashtra')
    state_code = db.Column(db.String(10), default='27')
    country = db.Column(db.String(100), default='India')
    pin_code = db.Column(db.String(20))
    phone = db.Column(db.String(30))
    email = db.Column(db.String(120))
    website = db.Column(db.String(120))
    gstin = db.Column(db.String(15))
    pan = db.Column(db.String(10))
    tan = db.Column(db.String(10))
    currency_symbol = db.Column(db.String(10), default='₹')
    currency_name = db.Column(db.String(20), default='INR')
    logo_path = db.Column(db.String(255))
    bank_name = db.Column(db.String(100))
    bank_account_no = db.Column(db.String(50))
    bank_ifsc = db.Column(db.String(20))
    bank_branch = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    financial_years = db.relationship('FinancialYear', backref='company', lazy=True, cascade='all, delete-orphan')
    settings = db.relationship('CompanySettings', backref='company', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Company {self.name}>'


class FinancialYear(db.Model):
    __tablename__ = 'financial_years'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    label = db.Column(db.String(20), nullable=False)  # e.g., '2026-27'
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    is_closed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class CompanySettings(db.Model):
    __tablename__ = 'company_settings'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False, unique=True)
    enable_gst = db.Column(db.Boolean, default=True)
    enable_godowns = db.Column(db.Boolean, default=True)
    enable_batches = db.Column(db.Boolean, default=False)
    enable_billwise = db.Column(db.Boolean, default=True)
    invoice_prefix = db.Column(db.String(10), default='INV')
    purchase_prefix = db.Column(db.String(10), default='PUR')
    receipt_prefix = db.Column(db.String(10), default='REC')
    payment_prefix = db.Column(db.String(10), default='PAY')
    journal_prefix = db.Column(db.String(10), default='JRN')
    contra_prefix = db.Column(db.String(10), default='CNT')
    credit_note_prefix = db.Column(db.String(10), default='CN')
    debit_note_prefix = db.Column(db.String(10), default='DN')
    ui_theme = db.Column(db.String(24), nullable=False, default='ocean')
    animations_enabled = db.Column(db.Boolean, nullable=False, default=True)
    ribbon_color = db.Column(db.String(7), nullable=False, default='#1e293b')
    background_color = db.Column(db.String(7), nullable=False, default='#f8fafc')
    invoice_layout = db.Column(db.Text, nullable=True)
    logo_data = db.Column(db.LargeBinary, nullable=True)
    logo_mimetype = db.Column(db.String(40), nullable=True)
    signature_data = db.Column(db.LargeBinary, nullable=True)
    signature_mimetype = db.Column(db.String(40), nullable=True)
