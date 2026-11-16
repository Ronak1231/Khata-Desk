from flask import Blueprint, abort, render_template, request, redirect, url_for, flash
from flask_login import current_user, login_required
from decimal import Decimal
from app.extensions import db
from app.models import Ledger, AccountGroup, Customer, Supplier, StockItem, StockGroup, Unit, Voucher
from app.models.audit import AuditLog
from app.services.tenant_service import current_company
from app.services.custom_field_service import (
    active_custom_fields,
    add_custom_values,
    validate_custom_values,
    update_custom_values,
    value_map_for_records,
    values_for_records,
)
from app.services.phone_service import phone_from_form

masters_bp = Blueprint('masters', __name__, url_prefix='/masters')


# ---------------- CUSTOMERS ----------------
@masters_bp.route('/customers')
@login_required
def customers():
    company = current_company()
    customer_query = Customer.query.filter_by(company_id=company.id)
    if not current_user.is_admin:
        customer_query = customer_query.filter_by(is_active=True)
    customer_list = customer_query.order_by(Customer.name).all()
    custom_values = values_for_records(company.id, 'customer', [customer.id for customer in customer_list])
    return render_template(
        'masters/customers.html',
        customers=customer_list,
        company=company,
        custom_values=custom_values,
        custom_input_fields=active_custom_fields(company.id, 'customer'),
        custom_input_values=value_map_for_records(
            company.id, 'customer', [customer.id for customer in customer_list]
        ),
    )


@masters_bp.route('/customers/create', methods=['GET', 'POST'])
@login_required
def create_customer():
    company = current_company()
    if request.method == 'POST':
        try:
            custom_values = validate_custom_values(request.form, company.id, 'customer')
            customer_values = _customer_profile_values(request.form)
        except ValueError as error:
            flash(str(error), 'danger')
            return redirect(url_for('masters.create_customer'))
        name = customer_values.pop('name')
        phone = customer_values['phone']

        # Find or create Sundry Debtors group
        debtors_group = AccountGroup.query.filter_by(company_id=company.id, name='Sundry Debtors').first()
        if not debtors_group:
            debtors_group = AccountGroup(company_id=company.id, name='Sundry Debtors', nature='Asset')
            db.session.add(debtors_group)
            db.session.flush()

        # Create Ledger
        ledger = Ledger(
            company_id=company.id,
            group_id=debtors_group.id,
            name=name,
            gstin=customer_values['gstin'],
            pan=customer_values['pan'],
            address=customer_values['address'],
            state=customer_values['state'],
            state_code=customer_values['state_code'],
            email=customer_values['email'],
            phone=phone,
            credit_days=customer_values['credit_days'],
            credit_limit=customer_values['credit_limit'],
        )
        db.session.add(ledger)
        db.session.flush()

        # Create Customer profile
        cust = Customer(
            company_id=company.id,
            ledger_id=ledger.id,
            name=name,
            **customer_values,
        )
        db.session.add(cust)
        db.session.flush()
        add_custom_values(company.id, 'customer', cust.id, custom_values)
        db.session.commit()

        flash(f'Customer "{name}" created successfully!', 'success')
        return redirect(url_for('masters.customers'))

    return render_template(
        'masters/customer_form.html',
        company=company,
        customer=None,
        custom_fields=active_custom_fields(company.id, 'customer'),
    )


@masters_bp.route('/customers/<int:customer_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_customer(customer_id):
    company = current_company()
    customer = Customer.query.filter_by(id=customer_id, company_id=company.id).first_or_404()
    if not customer.is_active and not current_user.is_admin:
        abort(404)
    if request.method == 'POST':
        try:
            custom_values = validate_custom_values(request.form, company.id, 'customer')
            customer_values = _customer_profile_values(request.form)
        except ValueError as error:
            flash(str(error), 'danger')
            return redirect(url_for('masters.edit_customer', customer_id=customer.id))

        for field, value in customer_values.items():
            setattr(customer, field, value)
        ledger = Ledger.query.filter_by(id=customer.ledger_id, company_id=company.id).first_or_404()
        ledger.name = customer.name
        ledger.gstin = customer.gstin
        ledger.pan = customer.pan
        ledger.address = customer.address
        ledger.state = customer.state
        ledger.state_code = customer.state_code
        ledger.email = customer.email
        ledger.phone = customer.phone
        ledger.credit_days = customer.credit_days
        ledger.credit_limit = customer.credit_limit
        update_custom_values(request.form, company.id, 'customer', customer.id)
        db.session.commit()
        flash(f'Customer "{customer.name}" updated successfully.', 'success')
        return redirect(url_for('masters.customers'))

    return render_template(
        'masters/customer_form.html',
        company=company,
        customer=customer,
        custom_fields=active_custom_fields(company.id, 'customer'),
        custom_values=value_map_for_records(company.id, 'customer', [customer.id]).get(customer.id, {}),
    )


def _customer_profile_values(form):
    values = {
        'name': form.get('name', '').strip(),
        'gstin': form.get('gstin', '').strip().upper() or None,
        'pan': form.get('pan', '').strip().upper() or None,
        'contact_person': form.get('contact_person', '').strip() or None,
        'email': form.get('email', '').strip() or None,
        'phone': phone_from_form(form),
        'mobile': phone_from_form(form, 'mobile'),
        'address': form.get('address', '').strip() or None,
        'city': form.get('city', '').strip() or None,
        'state': form.get('state', 'Maharashtra').strip() or None,
        'state_code': form.get('state_code', '27').strip() or None,
        'country': form.get('country', 'India').strip() or None,
        'pincode': form.get('pincode', '').strip() or None,
        'shipping_address': form.get('shipping_address', '').strip() or None,
    }
    limits = {
        'name': 150, 'gstin': 15, 'pan': 10, 'contact_person': 100,
        'email': 120, 'phone': 30, 'mobile': 30, 'address': 2000,
        'city': 100, 'state': 100, 'state_code': 10, 'country': 100,
        'pincode': 20, 'shipping_address': 2000,
    }
    if not values['name']:
        raise ValueError('Customer name is required.')
    for field, limit in limits.items():
        if values[field] and len(values[field]) > limit:
            raise ValueError(f'{field.replace("_", " ").title()} is too long.')
    try:
        credit_days = int(form.get('credit_days') or 30)
        credit_limit = Decimal(form.get('credit_limit') or '0')
    except (ValueError, ArithmeticError) as error:
        raise ValueError('Enter a valid credit period and credit limit.') from error
    if credit_days < 0 or not credit_limit.is_finite() or credit_limit < 0:
        raise ValueError('Credit period and credit limit must be non-negative.')
    values['credit_days'] = credit_days
    values['credit_limit'] = credit_limit
    return values


@masters_bp.post('/customers/<int:customer_id>/remove')
@login_required
def toggle_customer_active(customer_id):
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    customer = Customer.query.filter_by(id=customer_id, company_id=company.id).first_or_404()
    customer.is_active = not customer.is_active
    db.session.add(AuditLog(
        company_id=company.id,
        user_id=current_user.id,
        action='RESTORE' if customer.is_active else 'DELETE',
        entity_type='Customer',
        entity_id=customer.id,
        details=f'Customer {customer.name} {"restored to" if customer.is_active else "removed from"} active use.',
        ip_address=request.remote_addr,
    ))
    db.session.commit()
    state = 'restored' if customer.is_active else 'removed from active use'
    flash(f'Customer "{customer.name}" {state}. Existing accounting history was preserved.', 'success')
    return redirect(url_for('masters.customers'))


@masters_bp.route('/custom-fields/<entity_type>/<int:record_id>', methods=['POST'])
@login_required
def update_record_custom_fields(entity_type, record_id):
    company = current_company()
    if company is None:
        abort(404)
    if entity_type == 'customer':
        record = Customer.query.filter_by(id=record_id, company_id=company.id).first()
        destination = url_for('masters.customers')
    elif entity_type == 'product':
        record = StockItem.query.filter_by(id=record_id, company_id=company.id).first()
        destination = url_for('masters.items')
    elif entity_type == 'voucher':
        record = Voucher.query.filter_by(id=record_id, company_id=company.id, voucher_type='Sales').first()
        if record and not current_user.is_admin and record.created_by_id != current_user.id:
            abort(403)
        destination = url_for('vouchers.detail', voucher_id=record_id)
    else:
        abort(404)
    if not record:
        abort(404)
    if (
        not current_user.is_admin
        and isinstance(record, (Customer, StockItem))
        and not record.is_active
    ):
        abort(404)

    try:
        update_custom_values(request.form, company.id, entity_type, record_id)
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        flash(str(error), 'danger')
    else:
        flash('Custom field values saved.', 'success')
    return redirect(destination)


@masters_bp.route('/customers/<int:customer_id>/pricing', methods=['GET', 'POST'])
@login_required
def customer_pricing(customer_id):
    company = current_company()
    customer = db.session.get(Customer, customer_id)
    if not customer or customer.company_id != company.id:
        flash('Customer not found.', 'danger')
        return redirect(url_for('masters.customers'))
        
    if request.method == 'POST':
        item_ids = request.form.getlist('item_id[]')
        rates = request.form.getlist('custom_rate[]')
        
        # Clear existing prices
        from app.models.party import CustomerPrice
        CustomerPrice.query.filter_by(customer_id=customer.id).delete()
        
        # Add new prices
        for idx, i_id in enumerate(item_ids):
            if i_id and rates[idx]:
                item = StockItem.query.filter_by(id=i_id, company_id=company.id).first()
                if not item:
                    flash('One or more selected products do not belong to this company.', 'danger')
                    return redirect(url_for('masters.customer_pricing', customer_id=customer.id))
                rate = Decimal(str(rates[idx]))
                if rate > 0:
                    cp = CustomerPrice(customer_id=customer.id, item_id=int(i_id), custom_rate=rate)
                    db.session.add(cp)
        
        db.session.commit()
        flash(f'Pricing rules updated for {customer.name}', 'success')
        return redirect(url_for('masters.customers'))
        
    items = StockItem.query.filter_by(company_id=company.id).all()
    from app.models.party import CustomerPrice
    custom_prices = {cp.item_id: cp.custom_rate for cp in CustomerPrice.query.filter_by(customer_id=customer.id).all()}
    
    return render_template('masters/customer_pricing.html', company=company, customer=customer, items=items, custom_prices=custom_prices)


# ---------------- SUPPLIERS ----------------
@masters_bp.route('/suppliers')
@login_required
def suppliers():
    company = current_company()
    supplier_query = Supplier.query.filter_by(company_id=company.id)
    if not current_user.is_admin:
        supplier_query = supplier_query.filter_by(is_active=True)
    supplier_list = supplier_query.order_by(Supplier.name).all()
    return render_template('masters/suppliers.html', suppliers=supplier_list, company=company)


@masters_bp.post('/suppliers/<int:supplier_id>/remove')
@login_required
def toggle_supplier_active(supplier_id):
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    supplier = Supplier.query.filter_by(id=supplier_id, company_id=company.id).first_or_404()
    supplier.is_active = not supplier.is_active
    db.session.add(AuditLog(
        company_id=company.id,
        user_id=current_user.id,
        action='RESTORE' if supplier.is_active else 'DELETE',
        entity_type='Supplier',
        entity_id=supplier.id,
        details=f'Supplier {supplier.name} {"restored to" if supplier.is_active else "removed from"} active use.',
        ip_address=request.remote_addr,
    ))
    db.session.commit()
    state = 'restored' if supplier.is_active else 'removed from active use'
    flash(f'Supplier "{supplier.name}" {state}. Existing accounting history was preserved.', 'success')
    return redirect(url_for('masters.suppliers'))


@masters_bp.route('/suppliers/create', methods=['GET', 'POST'])
@login_required
def create_supplier():
    company = current_company()
    if request.method == 'POST':
        name = request.form.get('name')
        gstin = request.form.get('gstin')
        address = request.form.get('address')
        state = request.form.get('state', 'Maharashtra')
        state_code = request.form.get('state_code', '27')
        email = request.form.get('email')
        try:
            phone = phone_from_form(request.form)
        except ValueError as error:
            flash(str(error), 'danger')
            return redirect(url_for('masters.create_supplier'))

        creditors_group = AccountGroup.query.filter_by(company_id=company.id, name='Sundry Creditors').first()
        if not creditors_group:
            creditors_group = AccountGroup(company_id=company.id, name='Sundry Creditors', nature='Liability')
            db.session.add(creditors_group)
            db.session.flush()

        ledger = Ledger(
            company_id=company.id,
            group_id=creditors_group.id,
            name=name,
            gstin=gstin,
            address=address,
            state=state,
            state_code=state_code,
            email=email,
            phone=phone
        )
        db.session.add(ledger)
        db.session.flush()

        supp = Supplier(
            company_id=company.id,
            ledger_id=ledger.id,
            name=name,
            gstin=gstin,
            address=address,
            state=state,
            state_code=state_code,
            email=email,
            phone=phone
        )
        db.session.add(supp)
        db.session.commit()

        flash(f'Supplier "{name}" created successfully!', 'success')
        return redirect(url_for('masters.suppliers'))

    return render_template('masters/supplier_form.html', company=company)


# ---------------- STOCK ITEMS (PRODUCTS) ----------------
@masters_bp.route('/items')
@login_required
def items():
    company = current_company()
    item_query = StockItem.query.filter_by(company_id=company.id)
    if not current_user.is_admin:
        item_query = item_query.filter_by(is_active=True)
    item_list = item_query.order_by(StockItem.name).all()
    custom_values = values_for_records(company.id, 'product', [item.id for item in item_list])
    return render_template(
        'masters/items.html',
        items=item_list,
        company=company,
        custom_values=custom_values,
        custom_input_fields=active_custom_fields(company.id, 'product'),
        custom_input_values=value_map_for_records(
            company.id, 'product', [item.id for item in item_list]
        ),
    )


@masters_bp.route('/items/create', methods=['GET', 'POST'])
@login_required
def create_item():
    company = current_company()
    if request.method == 'POST':
        try:
            custom_values = validate_custom_values(request.form, company.id, 'product')
        except ValueError as error:
            flash(str(error), 'danger')
            return redirect(url_for('masters.create_item'))
        name = request.form.get('name')
        sku = request.form.get('sku')
        hsn_sac = request.form.get('hsn_sac')
        unit_id = request.form.get('unit_id', type=int)
        group_id = request.form.get('group_id', type=int)
        purchase_rate = request.form.get('purchase_rate', 0, type=float)
        selling_rate = request.form.get('selling_rate', 0, type=float)
        gst_rate = request.form.get('gst_rate', 18, type=float)
        opening_qty = request.form.get('opening_qty', 0, type=float)

        unit = Unit.query.filter_by(id=unit_id, company_id=company.id).first()
        group = StockGroup.query.filter_by(id=group_id, company_id=company.id).first() if group_id else None
        if not unit or (group_id and not group):
            flash('Select a valid unit and product group for this company.', 'danger')
            return redirect(url_for('masters.create_item'))

        item = StockItem(
            company_id=company.id,
            name=name,
            sku=sku,
            hsn_sac=hsn_sac,
            unit_id=unit.id,
            group_id=group.id if group else None,
            purchase_rate=Decimal(str(purchase_rate)),
            selling_rate=Decimal(str(selling_rate)),
            gst_rate=Decimal(str(gst_rate)),
            opening_qty=Decimal(str(opening_qty)),
            opening_rate=Decimal(str(purchase_rate)),
            opening_value=Decimal(str(opening_qty * purchase_rate))
        )
        db.session.add(item)
        db.session.flush()
        add_custom_values(company.id, 'product', item.id, custom_values)
        db.session.commit()

        flash(f'Product "{name}" created successfully!', 'success')
        return redirect(url_for('masters.items'))

    units = Unit.query.filter_by(company_id=company.id).all()
    groups = StockGroup.query.filter_by(company_id=company.id).all()
    return render_template(
        'masters/item_form.html',
        company=company,
        item=None,
        units=units,
        groups=groups,
        custom_fields=active_custom_fields(company.id, 'product'),
    )


@masters_bp.route('/items/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    company = current_company()
    item = StockItem.query.filter_by(id=item_id, company_id=company.id).first_or_404()
    if not item.is_active and not current_user.is_admin:
        abort(404)
    if request.method == 'POST':
        try:
            custom_values = validate_custom_values(request.form, company.id, 'product')
            purchase_rate = Decimal(request.form.get('purchase_rate', '0') or '0')
            selling_rate = Decimal(request.form.get('selling_rate', '0') or '0')
            gst_rate = Decimal(request.form.get('gst_rate', '0') or '0')
            opening_qty = Decimal(request.form.get('opening_qty', '0') or '0')
        except (ValueError, ArithmeticError) as error:
            flash(f'Enter valid product rates, tax, stock quantity, and custom field values. {error}', 'danger')
            return redirect(url_for('masters.edit_item', item_id=item.id))

        name = request.form.get('name', '').strip()
        unit_id = request.form.get('unit_id', type=int)
        group_id = request.form.get('group_id', type=int)
        unit = Unit.query.filter_by(id=unit_id, company_id=company.id).first()
        group = StockGroup.query.filter_by(id=group_id, company_id=company.id).first() if group_id else None
        if not name or not unit or (group_id and not group):
            flash('Enter a product name and select a valid unit and product group for this company.', 'danger')
            return redirect(url_for('masters.edit_item', item_id=item.id))
        if any(not value.is_finite() or value < 0 for value in (purchase_rate, selling_rate, gst_rate, opening_qty)):
            flash('Rates, tax, and opening quantity must be finite, non-negative numbers.', 'danger')
            return redirect(url_for('masters.edit_item', item_id=item.id))

        item.name = name
        item.sku = request.form.get('sku', '').strip() or None
        item.hsn_sac = request.form.get('hsn_sac', '').strip() or None
        item.unit_id = unit.id
        item.group_id = group.id if group else None
        item.purchase_rate = purchase_rate
        item.selling_rate = selling_rate
        item.gst_rate = gst_rate
        item.opening_qty = opening_qty
        item.opening_rate = purchase_rate
        item.opening_value = opening_qty * purchase_rate
        update_custom_values(request.form, company.id, 'product', item.id)
        db.session.commit()
        flash(f'Product "{item.name}" updated successfully.', 'success')
        return redirect(url_for('masters.items'))

    return render_template(
        'masters/item_form.html',
        company=company,
        item=item,
        units=Unit.query.filter_by(company_id=company.id).all(),
        groups=StockGroup.query.filter_by(company_id=company.id).all(),
        custom_fields=active_custom_fields(company.id, 'product'),
        custom_values=value_map_for_records(company.id, 'product', [item.id]).get(item.id, {}),
    )


@masters_bp.post('/items/<int:item_id>/remove')
@login_required
def toggle_item_active(item_id):
    if not current_user.is_admin:
        abort(403)
    company = current_company()
    item = StockItem.query.filter_by(id=item_id, company_id=company.id).first_or_404()
    item.is_active = not item.is_active
    db.session.add(AuditLog(
        company_id=company.id,
        user_id=current_user.id,
        action='RESTORE' if item.is_active else 'DELETE',
        entity_type='Item',
        entity_id=item.id,
        details=f'Product {item.name} {"restored to" if item.is_active else "removed from"} active use.',
        ip_address=request.remote_addr,
    ))
    db.session.commit()
    state = 'restored' if item.is_active else 'removed from active use'
    flash(f'Product "{item.name}" {state}. Existing invoice history and stock movements were preserved.', 'success')
    return redirect(url_for('masters.items'))


# ---------------- LEDGERS ----------------
@masters_bp.route('/ledgers')
@login_required
def ledgers():
    company = current_company()
    ledger_list = Ledger.query.filter_by(company_id=company.id).all()
    return render_template('masters/ledgers.html', ledgers=ledger_list, company=company)
