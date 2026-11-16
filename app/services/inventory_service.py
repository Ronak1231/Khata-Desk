from decimal import Decimal
from sqlalchemy import func
from app.extensions import db
from app.models.inventory import StockItem, StockTransaction, StockGroup, Warehouse
from app.models.accounting import Voucher


class InventoryService:

    @staticmethod
    def get_stock_balance(item_id, warehouse_id=None, as_of_date=None):
        """Calculate current closing stock quantity and value of an item."""
        item = db.session.get(StockItem, item_id)
        if not item:
            return Decimal('0.000'), Decimal('0.00')

        query_in = db.session.query(
            func.coalesce(func.sum(StockTransaction.quantity), 0).label('qty'),
            func.coalesce(func.sum(StockTransaction.amount), 0).label('amt')
        ).join(Voucher).filter(
            StockTransaction.item_id == item_id,
            StockTransaction.movement_type == 'IN',
            Voucher.status == 'Posted'
        )

        query_out = db.session.query(
            func.coalesce(func.sum(StockTransaction.quantity), 0).label('qty'),
            func.coalesce(func.sum(StockTransaction.amount), 0).label('amt')
        ).join(Voucher).filter(
            StockTransaction.item_id == item_id,
            StockTransaction.movement_type == 'OUT',
            Voucher.status == 'Posted'
        )

        if warehouse_id:
            query_in = query_in.filter(StockTransaction.warehouse_id == warehouse_id)
            query_out = query_out.filter(StockTransaction.warehouse_id == warehouse_id)

        if as_of_date:
            query_in = query_in.filter(StockTransaction.date <= as_of_date)
            query_out = query_out.filter(StockTransaction.date <= as_of_date)

        in_res = query_in.first()
        out_res = query_out.first()

        qty_in = Decimal(str(in_res.qty)) + Decimal(str(item.opening_qty or 0))
        amt_in = Decimal(str(in_res.amt)) + Decimal(str(item.opening_value or 0))

        qty_out = Decimal(str(out_res.qty))
        amt_out = Decimal(str(out_res.amt))

        closing_qty = qty_in - qty_out

        # Valuation using Average Cost
        avg_rate = (amt_in / qty_in) if qty_in > 0 else Decimal(str(item.selling_rate or 0))
        closing_val = closing_qty * avg_rate

        return closing_qty, closing_val

    @staticmethod
    def get_stock_summary(company_id, as_of_date=None):
        """Generate Stock Summary report for company."""
        items = StockItem.query.filter_by(company_id=company_id, is_active=True).all()
        summary = []
        total_value = Decimal('0.00')

        for item in items:
            closing_qty, closing_val = InventoryService.get_stock_balance(item.id, as_of_date=as_of_date)
            total_value += closing_val
            summary.append({
                'item_id': item.id,
                'name': item.name,
                'sku': item.sku,
                'group_name': item.group.name if item.group else '',
                'unit': item.unit.symbol if item.unit else '',
                'hsn_sac': item.hsn_sac,
                'closing_qty': closing_qty,
                'closing_val': closing_val,
                'rate': (closing_val / closing_qty) if closing_qty > 0 else item.selling_rate
            })

        return {
            'stock_items': summary,
            'total_value': total_value
        }
