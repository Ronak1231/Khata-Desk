from datetime import datetime
from decimal import Decimal
from app.extensions import db


class Customer(db.Model):
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    ledger_id = db.Column(db.Integer, db.ForeignKey('ledgers.id', ondelete='CASCADE'), nullable=False, unique=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(50))
    gstin = db.Column(db.String(15))
    pan = db.Column(db.String(10))
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    mobile = db.Column(db.String(30))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100), default='Maharashtra')
    state_code = db.Column(db.String(10), default='27')
    country = db.Column(db.String(100), default='India')
    pincode = db.Column(db.String(20))
    shipping_address = db.Column(db.Text)
    credit_days = db.Column(db.Integer, default=30)
    credit_limit = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ledger = db.relationship('Ledger', backref=db.backref('customer_profile', uselist=False))


class CustomerPrice(db.Model):
    __tablename__ = 'customer_prices'

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('stock_items.id', ondelete='CASCADE'), nullable=False)
    custom_rate = db.Column(db.Numeric(18, 2), nullable=False)

    customer = db.relationship('Customer', backref=db.backref('custom_prices', cascade='all, delete-orphan'))
    item = db.relationship('StockItem', backref='customer_prices')

class Supplier(db.Model):
    __tablename__ = 'suppliers'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    ledger_id = db.Column(db.Integer, db.ForeignKey('ledgers.id', ondelete='CASCADE'), nullable=False, unique=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(50))
    gstin = db.Column(db.String(15))
    pan = db.Column(db.String(10))
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    mobile = db.Column(db.String(30))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100), default='Maharashtra')
    state_code = db.Column(db.String(10), default='27')
    pincode = db.Column(db.String(20))
    credit_days = db.Column(db.Integer, default=30)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ledger = db.relationship('Ledger', backref=db.backref('supplier_profile', uselist=False))
