from datetime import datetime
from decimal import Decimal
from app.extensions import db


class TaxRate(db.Model):
    __tablename__ = 'tax_rates'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)  # GST 18%, GST 5%, GST 12%, GST 28%, Exempt
    rate = db.Column(db.Numeric(5, 2), nullable=False)
    cgst_rate = db.Column(db.Numeric(5, 2), nullable=False)
    sgst_rate = db.Column(db.Numeric(5, 2), nullable=False)
    igst_rate = db.Column(db.Numeric(5, 2), nullable=False)
    is_active = db.Column(db.Boolean, default=True)


class GSTConfig(db.Model):
    __tablename__ = 'gst_configs'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False, unique=True)
    gstin = db.Column(db.String(15), nullable=False)
    registration_type = db.Column(db.String(30), default='Regular')  # Regular, Composition, SEZ
    state = db.Column(db.String(100), default='Maharashtra')
    state_code = db.Column(db.String(10), default='27')
    legal_name = db.Column(db.String(150))
    trade_name = db.Column(db.String(150))
    e_invoice_enabled = db.Column(db.Boolean, default=False)
    e_way_bill_enabled = db.Column(db.Boolean, default=False)
