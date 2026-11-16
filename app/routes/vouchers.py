from io import BytesIO
from flask import Blueprint, abort, render_template, request, redirect, url_for, flash, send_file, jsonify
from flask_login import login_required, current_user
from datetime import date, datetime
from decimal import Decimal
from app.extensions import db
from app.models import (
    Voucher, VoucherLine, StockTransaction, Customer, Supplier, StockItem,
    Unit, Warehouse, Ledger, AccountGroup,
)
from app.models.party import CustomerPrice
from app.services.accounting_service import AccountingService
from app.services.tax_engine import TaxEngine
from app.services.pdf_service import PDFService
from app.utils import generate_voucher_number, get_current_fy_label
from app.services.tenant_service import current_company
from app.services.report_period import report_period
from app.services.custom_field_service import (
    active_custom_fields,
    validate_custom_values,
    update_custom_values,
    value_map_for_records,
    values_for_records,
)
from app.models.audit import AuditLog

vouchers_bp = Blueprint('vouchers', __name__, url_prefix='/vouchers')


@vouchers_bp.route('/')
@login_required
def index():
    company = current_company()
    try:
        period = report_period(company.id, request.args)
    except ValueError as error:
        abort(400, description=str(error))
    voucher_type = request.args.get('type')
    query = Voucher.query.filter(
        Voucher.company_id == company.id,
        Voucher.date >= period['from_date'],
        Voucher.date <= period['to_date'],
    )
    if not current_user.is_admin:
        query = query.filter_by(created_by_id=current_user.id, status='Posted')
    if voucher_type:
        query = query.filter_by(voucher_type=voucher_type)
    voucher_list = query.order_by(Voucher.date.desc(), Voucher.id.desc()).all()

    return render_template(
        'vouchers/index.html',
        vouchers=voucher_list,
        voucher_type=voucher_type,
        company=company,
        **period,
    )


@vouchers_bp.route('/<int:voucher_id>')
@login_required
def detail(voucher_id):
    company = current_company()
    voucher = db.session.get(Voucher, voucher_id)
    if (
        not voucher or voucher.company_id != company.id
        or (not current_user.is_admin and voucher.created_by_id != current_user.id)
    ):
        flash('Voucher not found.', 'danger')
        return redirect(url_for('vouchers.index'))

    voucher_custom_values = values_for_records(company.id, 'voucher', [voucher.id]).get(voucher.id, [])
    customer = Customer.query.filter_by(ledger_id=voucher.party_ledger_id).first() if voucher.party_ledger_id else None
    customer_custom_values = (
        values_for_records(company.id, 'customer', [customer.id]).get(customer.id, [])
        if customer and customer.company_id == company.id else []
    )
    return render_template(
        'vouchers/detail.html',
        voucher=voucher,
        company=company,
        voucher_custom_values=voucher_custom_values,
        customer_custom_values=customer_custom_values,
        custom_input_fields=active_custom_fields(company.id, 'voucher'),
        custom_input_values=value_map_for_records(company.id, 'voucher', [voucher.id]).get(voucher.id, {}),
    )


# ---------------- CREATE SALES INVOICE ----------------
@vouchers_bp.route('/sales/create', methods=['GET', 'POST'])
@login_required
def create_sales():
    company = current_company()

    if request.method == 'POST':
        try:
            custom_field_values = validate_custom_values(request.form, company.id, 'voucher')
        except ValueError as error:
            flash(str(error), 'danger')
            return redirect(url_for('vouchers.create_sales'))
        customer_id = request.form.get('customer_id', type=int)
        voucher_date_str = request.form.get('voucher_date')
        reference_no = request.form.get('reference_no')
        narration = request.form.get('narration')

        voucher_date = datetime.strptime(voucher_date_str, '%Y-%m-%d').date() if voucher_date_str else date.today()

        customer = Customer.query.filter_by(
            id=customer_id,
            company_id=company.id,
            is_active=True,
        ).first()
        if not customer:
            flash('Please select a valid customer.', 'danger')
            return redirect(url_for('vouchers.create_sales'))

        # Fetch form items array
        item_ids = request.form.getlist('item_id[]')
        quantities = request.form.getlist('quantity[]')
        rates = request.form.getlist('rate[]')

        if not item_ids or len(item_ids) == 0:
            flash('Invoice must contain at least one item line.', 'danger')
            return redirect(url_for('vouchers.create_sales'))

        # Get sales ledger
        sales_ledger = Ledger.query.filter_by(company_id=company.id, name='Sales Account').first()
        cgst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output CGST').first()
        sgst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output SGST').first()
        igst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output IGST').first()

        lines = []
        stock_lines = []
        wh_main = Warehouse.query.filter_by(company_id=company.id, is_default=True).first()

        tot_taxable = Decimal('0.00')
        tot_cgst = Decimal('0.00')
        tot_sgst = Decimal('0.00')
        tot_igst = Decimal('0.00')

        for i in range(len(item_ids)):
            if not item_ids[i]:
                continue
            item = StockItem.query.filter_by(
                id=int(item_ids[i]),
                company_id=company.id,
                is_active=True,
            ).first()
            if not item:
                flash('One or more selected products do not belong to this company.', 'danger')
                return redirect(url_for('vouchers.create_sales'))
            qty = Decimal(str(quantities[i]))
            rate = Decimal(str(rates[i]))
            amt = qty * rate
            tot_taxable += amt

            # Calculate GST using Tax Engine
            tax_res = TaxEngine.calculate_gst(
                taxable_amount=amt,
                gst_rate=item.gst_rate,
                company_state_code=company.state_code,
                party_state_code=customer.state_code
            )

            tot_cgst += tax_res['cgst_amount']
            tot_sgst += tax_res['sgst_amount']
            tot_igst += tax_res['igst_amount']

            lines.append({
                'ledger_id': sales_ledger.id,
                'debit': Decimal('0.00'),
                'credit': amt,
                'item_id': item.id,
                'quantity': qty,
                'unit_id': item.unit_id,
                'rate': rate,
                'amount': amt,
                'hsn_sac': item.hsn_sac,
                'gst_rate': item.gst_rate,
                'cgst_rate': tax_res['cgst_rate'],
                'cgst_amount': tax_res['cgst_amount'],
                'sgst_rate': tax_res['sgst_rate'],
                'sgst_amount': tax_res['sgst_amount'],
                'igst_rate': tax_res['igst_rate'],
                'igst_amount': tax_res['igst_amount']
            })

            stock_lines.append({
                'item_id': item.id,
                'warehouse_id': wh_main.id if wh_main else None,
                'movement_type': 'OUT',
                'quantity': qty,
                'rate': rate,
                'amount': amt
            })

        # Add Tax Ledger Lines
        if tot_cgst > 0:
            lines.append({'ledger_id': cgst_ledger.id, 'debit': Decimal('0.00'), 'credit': tot_cgst, 'cgst_amount': tot_cgst})
        if tot_sgst > 0:
            lines.append({'ledger_id': sgst_ledger.id, 'debit': Decimal('0.00'), 'credit': tot_sgst, 'sgst_amount': tot_sgst})
        if tot_igst > 0:
            lines.append({'ledger_id': igst_ledger.id, 'debit': Decimal('0.00'), 'credit': tot_igst, 'igst_amount': tot_igst})

        # Add Customer Debit Line
        final_bill_amount = (tot_taxable + tot_cgst + tot_sgst + tot_igst).quantize(Decimal('1'))
        lines.append({
            'ledger_id': customer.ledger_id,
            'debit': final_bill_amount,
            'credit': Decimal('0.00')
        })

        # Generate Voucher Number
        sales_count = Voucher.query.filter_by(company_id=company.id, voucher_type='Sales').count() + 1
        voucher_number = generate_voucher_number('INV', sales_count, get_current_fy_label())

        try:
            voucher = AccountingService.post_voucher(
                company_id=company.id,
                voucher_type='Sales',
                voucher_number=voucher_number,
                voucher_date=voucher_date,
                lines=lines,
                party_ledger_id=customer.ledger_id,
                narration=narration,
                reference_no=reference_no,
                stock_lines=stock_lines,
                user_id=current_user.id,
                custom_field_values=custom_field_values,
            )
            flash(f'Sales Invoice #{voucher.voucher_number} generated successfully!', 'success')
            return redirect(url_for('vouchers.detail', voucher_id=voucher.id))
        except Exception as e:
            flash(f'Error posting voucher: {str(e)}', 'danger')
            return redirect(url_for('vouchers.create_sales'))

    customers = Customer.query.filter_by(company_id=company.id, is_active=True).all()
    items = StockItem.query.filter_by(company_id=company.id, is_active=True).all()
    today_str = date.today().strftime('%Y-%m-%d')
    customer_custom_values = values_for_records(
        company.id, 'customer', [customer.id for customer in customers]
    )
    item_custom_values = values_for_records(
        company.id, 'product', [item.id for item in items]
    )
    return render_template(
        'vouchers/sales_form.html',
        company=company,
        voucher=None,
        is_edit=False,
        customers=customers,
        items=items,
        today_str=today_str,
        custom_fields=active_custom_fields(company.id, 'voucher'),
        customer_custom_values=customer_custom_values,
        item_custom_values=item_custom_values,
    )


@vouchers_bp.route('/<int:voucher_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_sales(voucher_id):
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    voucher = Voucher.query.filter_by(
        id=voucher_id,
        company_id=company.id,
        voucher_type='Sales',
        status='Posted',
    ).first_or_404()

    if request.method == 'POST':
        try:
            custom_field_values = validate_custom_values(request.form, company.id, 'voucher')
            voucher_date = datetime.strptime(request.form.get('voucher_date', ''), '%Y-%m-%d').date()
            quantities = [Decimal(value) for value in request.form.getlist('quantity[]')]
            rates = [Decimal(value) for value in request.form.getlist('rate[]')]
        except (ValueError, ArithmeticError) as error:
            flash(f'Enter a valid invoice date, quantities, rates, and custom field values. {error}', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))

        customer = Customer.query.filter_by(
            id=request.form.get('customer_id', type=int),
            company_id=company.id,
        ).first()
        item_ids = request.form.getlist('item_id[]')
        if not customer:
            flash('Please select a valid customer.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
        if not item_ids or len(item_ids) != len(quantities) or len(item_ids) != len(rates):
            flash('The invoice must contain at least one complete product line.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
        if any(not qty.is_finite() or qty <= 0 for qty in quantities):
            flash('Product quantities must be finite numbers greater than zero.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
        if any(not rate.is_finite() or rate < 0 for rate in rates):
            flash('Product rates must be finite, non-negative numbers.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))

        sales_ledger = Ledger.query.filter_by(company_id=company.id, name='Sales Account').first()
        cgst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output CGST').first()
        sgst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output SGST').first()
        igst_ledger = Ledger.query.filter_by(company_id=company.id, name='Output IGST').first()
        if not sales_ledger:
            flash('The Sales Account ledger is missing. Contact your administrator before editing this invoice.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))

        warehouse = Warehouse.query.filter_by(company_id=company.id, is_default=True).first()
        lines = []
        stock_lines = []
        subtotal = Decimal('0.00')
        total_cgst = Decimal('0.00')
        total_sgst = Decimal('0.00')
        total_igst = Decimal('0.00')
        for item_id, quantity, rate in zip(item_ids, quantities, rates):
            try:
                item_id_value = int(item_id)
            except (ValueError, TypeError):
                flash('Select a valid product for every invoice line.', 'danger')
                return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
            item = StockItem.query.filter_by(id=item_id_value, company_id=company.id).first()
            if not item:
                flash('One or more selected products do not belong to this company.', 'danger')
                return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
            amount = quantity * rate
            tax = TaxEngine.calculate_gst(
                taxable_amount=amount,
                gst_rate=item.gst_rate,
                company_state_code=company.state_code,
                party_state_code=customer.state_code,
            )
            subtotal += amount
            total_cgst += tax['cgst_amount']
            total_sgst += tax['sgst_amount']
            total_igst += tax['igst_amount']
            lines.append(VoucherLine(
                ledger_id=sales_ledger.id,
                credit=amount,
                item_id=item.id,
                quantity=quantity,
                unit_id=item.unit_id,
                rate=rate,
                amount=amount,
                hsn_sac=item.hsn_sac,
                gst_rate=item.gst_rate,
                cgst_rate=tax['cgst_rate'],
                cgst_amount=tax['cgst_amount'],
                sgst_rate=tax['sgst_rate'],
                sgst_amount=tax['sgst_amount'],
                igst_rate=tax['igst_rate'],
                igst_amount=tax['igst_amount'],
            ))
            stock_lines.append(StockTransaction(
                company_id=company.id,
                item_id=item.id,
                warehouse_id=warehouse.id if warehouse else None,
                date=voucher_date,
                movement_type='OUT',
                quantity=quantity,
                rate=rate,
                amount=amount,
            ))

        if (
            (total_cgst and not cgst_ledger)
            or (total_sgst and not sgst_ledger)
            or (total_igst and not igst_ledger)
        ):
            flash('A required output tax ledger is missing. Contact your administrator before editing this invoice.', 'danger')
            return redirect(url_for('vouchers.edit_sales', voucher_id=voucher.id))
        for ledger, amount in (
            (cgst_ledger, total_cgst),
            (sgst_ledger, total_sgst),
            (igst_ledger, total_igst),
        ):
            if amount:
                lines.append(VoucherLine(ledger_id=ledger.id, credit=amount))

        grand_total = (subtotal + total_cgst + total_sgst + total_igst).quantize(Decimal('1'))
        lines.append(VoucherLine(ledger_id=customer.ledger_id, debit=grand_total))
        raw_total = subtotal + total_cgst + total_sgst + total_igst

        voucher.lines.clear()
        voucher.stock_transactions.clear()
        voucher.lines.extend(lines)
        voucher.stock_transactions.extend(stock_lines)
        voucher.party_ledger_id = customer.ledger_id
        voucher.date = voucher_date
        voucher.reference_no = request.form.get('reference_no', '').strip() or None
        voucher.narration = request.form.get('narration', '').strip() or None
        voucher.subtotal = subtotal
        voucher.tax_amount = total_cgst + total_sgst + total_igst
        voucher.cgst_amount = total_cgst
        voucher.sgst_amount = total_sgst
        voucher.igst_amount = total_igst
        voucher.round_off = grand_total - raw_total
        voucher.total_amount = grand_total
        update_custom_values(request.form, company.id, 'voucher', voucher.id)
        db.session.add(AuditLog(
            company_id=company.id,
            user_id=current_user.id,
            action='UPDATE',
            entity_type='Voucher',
            entity_id=voucher.id,
            details=f'Updated Sales Invoice {voucher.voucher_number}.',
        ))
        db.session.commit()
        flash(f'Sales Invoice #{voucher.voucher_number} updated successfully.', 'success')
        return redirect(url_for('vouchers.detail', voucher_id=voucher.id))

    customers = Customer.query.filter_by(company_id=company.id).all()
    items = StockItem.query.filter_by(company_id=company.id).all()
    customer_custom_values = values_for_records(
        company.id, 'customer', [customer.id for customer in customers]
    )
    item_custom_values = values_for_records(company.id, 'product', [item.id for item in items])
    return render_template(
        'vouchers/sales_form.html',
        company=company,
        voucher=voucher,
        is_edit=True,
        customers=customers,
        items=items,
        today_str=voucher.date.strftime('%Y-%m-%d'),
        custom_fields=active_custom_fields(company.id, 'voucher'),
        customer_custom_values=customer_custom_values,
        item_custom_values=item_custom_values,
        custom_values=value_map_for_records(company.id, 'voucher', [voucher.id]).get(voucher.id, {}),
    )


@vouchers_bp.post('/<int:voucher_id>/cancel')
@login_required
def cancel_sales(voucher_id):
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    voucher = Voucher.query.filter_by(
        id=voucher_id,
        company_id=company.id,
        voucher_type='Sales',
        status='Posted',
    ).first_or_404()
    voucher.status = 'Cancelled'
    db.session.add(AuditLog(
        company_id=company.id,
        user_id=current_user.id,
        action='CANCEL',
        entity_type='Voucher',
        entity_id=voucher.id,
        details=f'Sales invoice {voucher.voucher_number} cancelled; accounting and stock history retained.',
        ip_address=request.remote_addr,
    ))
    db.session.commit()
    flash(f'Sales invoice #{voucher.voucher_number} cancelled. Its record and audit history were retained.', 'success')
    return redirect(url_for('vouchers.index'))


# ---------------- DOWNLOAD PDF INVOICE ----------------
@vouchers_bp.route('/<int:voucher_id>/pdf')
@login_required
def download_pdf(voucher_id):
    company = current_company()
    voucher = db.session.get(Voucher, voucher_id)
    if (
        not voucher or voucher.company_id != company.id
        or (not current_user.is_admin and voucher.created_by_id != current_user.id)
    ):
        flash('Invoice not found.', 'danger')
        return redirect(url_for('vouchers.index'))
    if voucher.status != 'Posted':
        flash('Cancelled invoices cannot be downloaded as active tax invoices.', 'warning')
        return redirect(url_for('vouchers.detail', voucher_id=voucher.id))

    customer = Customer.query.filter_by(ledger_id=voucher.party_ledger_id).first() if voucher.party_ledger_id else None

    pdf_filename = f"Invoice_{voucher.voucher_number.replace('/', '_')}.pdf"
    pdf_file = BytesIO()
    PDFService.generate_invoice_pdf(voucher, company, customer, pdf_file)
    pdf_file.seek(0)
    return send_file(pdf_file, as_attachment=True, download_name=pdf_filename, mimetype='application/pdf')


# ---------------- API ENDPOINTS ----------------
@vouchers_bp.route('/api/item-rate')
@login_required
def get_item_rate():
    customer_id = request.args.get('customer_id', type=int)
    item_id = request.args.get('item_id', type=int)
    
    if not item_id:
        return jsonify({'rate': 0.0})
        
    company = current_company()
    item = StockItem.query.filter_by(id=item_id, company_id=company.id).first()
    if not item:
        return jsonify({'error': 'Product not found for this company.'}), 404
        
    if customer_id:
        customer = Customer.query.filter_by(id=customer_id, company_id=company.id).first()
        if not customer:
            return jsonify({'error': 'Customer not found for this company.'}), 404
        custom_price = CustomerPrice.query.filter_by(customer_id=customer_id, item_id=item_id).first()
        if custom_price:
            return jsonify({'rate': float(custom_price.custom_rate)})
            
    return jsonify({'rate': float(item.selling_rate)})
