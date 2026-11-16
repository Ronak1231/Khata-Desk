from datetime import datetime, date
from decimal import Decimal
from app.extensions import db


class StockGroup(db.Model):
    __tablename__ = 'stock_groups'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('stock_groups.id', ondelete='SET NULL'))

    items = db.relationship('StockItem', backref='group', lazy='dynamic')
    children = db.relationship('StockGroup', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')


class Unit(db.Model):
    __tablename__ = 'units'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)  # Pieces, Kg, Box, Metre, Nos
    symbol = db.Column(db.String(20), nullable=False)  # PCS, KG, BOX, MTR, NOS
    decimal_places = db.Column(db.Integer, default=2)


class Warehouse(db.Model):
    __tablename__ = 'warehouses'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)  # Main Warehouse, Godown A
    address = db.Column(db.Text)
    is_default = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)


class StockItem(db.Model):
    __tablename__ = 'stock_items'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('stock_groups.id'))
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(50))
    hsn_sac = db.Column(db.String(20))
    description = db.Column(db.Text)

    # Pricing & Valuation
    purchase_rate = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    selling_rate = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    mrp = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    gst_rate = db.Column(db.Numeric(5, 2), default=Decimal('18.00'))  # Default 18%

    # Stock
    opening_qty = db.Column(db.Numeric(18, 3), default=Decimal('0.000'))
    opening_rate = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    opening_value = db.Column(db.Numeric(18, 2), default=Decimal('0.00'))
    min_reorder_level = db.Column(db.Numeric(18, 3), default=Decimal('0.000'))

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    unit = db.relationship('Unit')

    def __repr__(self):
        return f'<StockItem {self.name}>'


class StockTransaction(db.Model):
    __tablename__ = 'stock_transactions'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    voucher_id = db.Column(db.Integer, db.ForeignKey('vouchers.id', ondelete='CASCADE'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('stock_items.id'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'))
    date = db.Column(db.Date, nullable=False, default=date.today)
    movement_type = db.Column(db.String(10), nullable=False)  # 'IN' or 'OUT'
    quantity = db.Column(db.Numeric(18, 3), nullable=False)
    rate = db.Column(db.Numeric(18, 2), nullable=False)
    amount = db.Column(db.Numeric(18, 2), nullable=False)

    item = db.relationship('StockItem')
    warehouse = db.relationship('Warehouse')
