import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import CustomField, CustomFieldValue


ENTITY_TYPES = {
    'customer': 'Customer',
    'product': 'Product',
    'voucher': 'Sales invoice',
}
FIELD_TYPES = {'text', 'number', 'date', 'dropdown'}


def active_custom_fields(company_id, entity_type):
    return CustomField.query.filter_by(
        company_id=company_id,
        entity_type=entity_type,
        is_active=True,
    ).order_by(CustomField.id).all()


def parse_field_definition(form, company_id):
    entity_type = form.get('entity_type', '')
    label = form.get('label', '').strip()
    field_type = form.get('field_type', '')
    if entity_type not in ENTITY_TYPES:
        raise ValueError('Choose customers, products, or sales invoices.')
    if CustomField.query.filter_by(
        company_id=company_id,
        entity_type=entity_type,
        is_active=True,
    ).count() >= 30:
        raise ValueError('A maximum of 30 active custom fields is allowed for each form.')
    if not label or len(label) > 80:
        raise ValueError('Field label is required and must be no more than 80 characters.')
    if field_type not in FIELD_TYPES:
        raise ValueError('Choose text, number, date, or dropdown as the field type.')

    key = re.sub(r'[^a-z0-9]+', '_', label.lower()).strip('_')[:64]
    if not key:
        raise ValueError('Use a field label containing at least one letter or number.')
    options_json = None
    if field_type == 'dropdown':
        options = [option.strip() for option in form.get('options', '').splitlines() if option.strip()]
        if len(options) < 2 or len(options) > 30:
            raise ValueError('A dropdown needs between 2 and 30 options, one per line.')
        if any(len(option) > 70 for option in options) or len({option.casefold() for option in options}) != len(options):
            raise ValueError('Dropdown options must be unique and no more than 70 characters each.')
        options_json = json.dumps(options)

    if CustomField.query.filter_by(company_id=company_id, entity_type=entity_type, key=key).first():
        raise ValueError('A field with this label already exists for that record type.')
    return CustomField(
        company_id=company_id,
        entity_type=entity_type,
        key=key,
        label=label,
        field_type=field_type,
        options_json=options_json,
        include_in_pdf=request_checkbox(form, 'include_in_pdf'),
    )


def request_checkbox(form, key):
    return form.get(key) == 'on'


def validate_custom_values(form, company_id, entity_type):
    fields = active_custom_fields(company_id, entity_type)
    validated = []
    for field in fields:
        raw_value = form.get(f'custom_field_{field.id}', '').strip()
        if not raw_value:
            continue
        if len(raw_value) > 500:
            raise ValueError(f'{field.label} must be no more than 500 characters.')
        if field.field_type == 'number':
            try:
                number = Decimal(raw_value)
            except InvalidOperation as error:
                raise ValueError(f'{field.label} must be a valid number.') from error
            if not number.is_finite():
                raise ValueError(f'{field.label} must be a finite number.')
            raw_value = format(number, 'f')
        elif field.field_type == 'date':
            try:
                raw_value = date.fromisoformat(raw_value).isoformat()
            except ValueError as error:
                raise ValueError(f'{field.label} must be a valid date.') from error
        elif field.field_type == 'dropdown':
            try:
                options = json.loads(field.options_json or '[]')
            except ValueError:
                options = []
            if raw_value not in options:
                raise ValueError(f'Choose a valid option for {field.label}.')
        validated.append((field, raw_value))
    return validated


def add_custom_values(company_id, entity_type, record_id, values):
    for field, value in values:
        if field.company_id != company_id or field.entity_type != entity_type:
            raise ValueError('A custom field does not belong to this company or record type.')
        db.session.add(CustomFieldValue(
            company_id=company_id,
            entity_type=entity_type,
            record_id=record_id,
            field_id=field.id,
            value=value,
        ))


def update_custom_values(form, company_id, entity_type, record_id):
    validated = {
        field.id: value
        for field, value in validate_custom_values(form, company_id, entity_type)
    }
    fields = active_custom_fields(company_id, entity_type)
    for field in fields:
        existing = CustomFieldValue.query.filter_by(
            company_id=company_id,
            entity_type=entity_type,
            field_id=field.id,
            record_id=record_id,
        ).first()
        value = validated.get(field.id)
        if value is None:
            if existing:
                db.session.delete(existing)
        elif existing:
            existing.value = value
        else:
            db.session.add(CustomFieldValue(
                company_id=company_id,
                entity_type=entity_type,
                record_id=record_id,
                field_id=field.id,
                value=value,
            ))


def values_for_records(company_id, entity_type, record_ids, pdf_only=False):
    if not record_ids:
        return {}
    query = CustomFieldValue.query.join(CustomField).filter(
        CustomFieldValue.company_id == company_id,
        CustomFieldValue.entity_type == entity_type,
        CustomFieldValue.record_id.in_(record_ids),
        CustomField.company_id == company_id,
        CustomField.entity_type == entity_type,
        CustomField.is_active.is_(True),
    )
    if pdf_only:
        query = query.filter(CustomField.include_in_pdf.is_(True))
    result = {}
    for value in query.order_by(CustomField.id):
        result.setdefault(value.record_id, []).append((value.field.label, value.value))
    return result


def value_map_for_records(company_id, entity_type, record_ids):
    if not record_ids:
        return {}
    values = CustomFieldValue.query.join(CustomField).filter(
        CustomFieldValue.company_id == company_id,
        CustomFieldValue.entity_type == entity_type,
        CustomFieldValue.record_id.in_(record_ids),
        CustomField.company_id == company_id,
        CustomField.entity_type == entity_type,
        CustomField.is_active.is_(True),
    ).all()
    result = {record_id: {} for record_id in record_ids}
    for item in values:
        result[item.record_id][item.field_id] = item.value
    return result


def display_values_for_record(company_id, entity_type, record_id):
    return values_for_records(company_id, entity_type, [record_id]).get(record_id, [])
