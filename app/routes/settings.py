from io import BytesIO
import re
from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func

from app.extensions import db
from app.models import CustomField, StockGroup, Unit
from app.services.custom_field_service import ENTITY_TYPES, parse_field_definition
from app.services.customization_service import (
    DEFAULT_INVOICE_LAYOUT,
    INVOICE_SECTIONS,
    invoice_layout_from_form,
    normalize_invoice_layout,
)
from app.services.tenant_service import current_company
from app.services.phone_service import phone_from_form


settings_bp = Blueprint('settings', __name__, url_prefix='/settings')
THEMES = {
    'ocean': 'Ocean blue',
    'forest': 'Forest green',
    'sunset': 'Warm sunset',
    'violet': 'Soft violet',
    'slate': 'Modern slate',
}
MAX_LOGO_BYTES = 2 * 1024 * 1024
ALLOWED_LOGO_FORMATS = {
    'PNG': 'image/png',
    'JPEG': 'image/jpeg',
    'WEBP': 'image/webp',
}


@settings_bp.before_request
@login_required
def require_company_admin():
    if request.endpoint not in {'settings.logo', 'settings.signature'} and not current_user.is_admin:
        abort(403)


@settings_bp.route('/', methods=['GET', 'POST'])
def index():
    company = current_company()
    if company is None:
        abort(404)
    if company.settings is None:
        from app.models import CompanySettings
        company.settings = CompanySettings(company_id=company.id)
        db.session.flush()

    settings = company.settings
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'company':
            saved = _save_company(company)
            tab = 'organization'
        elif action == 'appearance':
            saved = _save_appearance(settings)
            tab = 'appearance'
        elif action == 'invoice':
            saved = _save_invoice(settings)
            tab = 'invoice-design'
        elif action == 'custom_field':
            saved = _save_custom_field(company.id)
            tab = 'custom-fields'
        elif action == 'master_values':
            saved = _save_master_values(company.id)
            tab = 'product-values'
        else:
            abort(400)
        if saved:
            db.session.commit()
        else:
            db.session.rollback()
        return redirect(url_for('settings.index', tab=tab))

    requested_tab = request.args.get('tab', 'organization')
    if requested_tab not in {'organization', 'appearance', 'product-values', 'custom-fields', 'invoice-design'}:
        requested_tab = 'organization'

    return render_template(
        'settings/index.html',
        company=company,
        settings=settings,
        themes=THEMES,
        invoice_layout=normalize_invoice_layout(settings.invoice_layout or DEFAULT_INVOICE_LAYOUT),
        invoice_sections=INVOICE_SECTIONS,
        custom_fields=CustomField.query.filter_by(company_id=company.id).order_by(CustomField.id).all(),
        custom_field_entities=ENTITY_TYPES,
        units=Unit.query.filter_by(company_id=company.id).order_by(Unit.name).all(),
        stock_groups=StockGroup.query.filter_by(company_id=company.id).order_by(StockGroup.name).all(),
        active_tab=requested_tab,
    )


@settings_bp.post('/custom-fields/<int:field_id>/toggle')
def toggle_custom_field(field_id):
    company = current_company()
    if company is None:
        abort(404)
    field = CustomField.query.filter_by(id=field_id, company_id=company.id).first()
    if not field:
        abort(404)
    field.is_active = request.form.get('is_active') == 'true'
    db.session.commit()
    flash(f'Custom field "{field.label}" {"enabled" if field.is_active else "disabled"}.', 'success')
    return redirect(url_for('settings.index', tab='custom-fields') + '#custom-fields')


@settings_bp.get('/logo')
def logo():
    company = current_company()
    if company is None or company.settings is None or not company.settings.logo_data:
        abort(404)
    response = send_file(
        BytesIO(company.settings.logo_data),
        mimetype=company.settings.logo_mimetype or 'application/octet-stream',
        download_name='company-logo',
        max_age=0,
        conditional=False,
    )
    response.headers['Cache-Control'] = 'no-store, max-age=0'
    return response


@settings_bp.get('/signature')
def signature():
    company = current_company()
    if company is None or company.settings is None or not company.settings.signature_data:
        abort(404)
    response = send_file(
        BytesIO(company.settings.signature_data),
        mimetype=company.settings.signature_mimetype or 'application/octet-stream',
        download_name='company-signature',
        max_age=0,
        conditional=False,
    )
    response.headers['Cache-Control'] = 'no-store, max-age=0'
    return response


def _save_company(company):
    fields = {
        'name': (150, True),
        'mailing_name': (150, False),
        'address': (2000, False),
        'state': (100, False),
        'state_code': (10, False),
        'country': (100, False),
        'pin_code': (20, False),
        'phone': (30, False),
        'email': (120, False),
        'website': (120, False),
        'gstin': (15, False),
        'pan': (10, False),
        'tan': (10, False),
        'bank_name': (100, False),
        'bank_account_no': (50, False),
        'bank_ifsc': (20, False),
        'bank_branch': (100, False),
    }
    values = {}
    for field, (limit, required) in fields.items():
        value = request.form.get(field, '').strip()
        if required and not value:
            flash('Organization name is required.', 'danger')
            return False
        if len(value) > limit:
            flash(f'{field.replace("_", " ").title()} is too long.', 'danger')
            return False
        values[field] = value or None
    try:
        values['phone'] = phone_from_form(request.form)
    except ValueError as error:
        flash(str(error), 'danger')
        return False

    logo_valid, logo_content, logo_mimetype = _read_image_upload('logo', 'logo')
    signature_valid, signature_content, signature_mimetype = _read_image_upload('signature', 'signature')
    if not logo_valid or not signature_valid:
        return False

    for field, value in values.items():
        setattr(company, field, value)
    company.updated_at = datetime.utcnow()
    if logo_content is not None:
        company.settings.logo_data = logo_content
        company.settings.logo_mimetype = logo_mimetype
    elif request.form.get('remove_logo') == '1':
        company.settings.logo_data = None
        company.settings.logo_mimetype = None
    if signature_content is not None:
        company.settings.signature_data = signature_content
        company.settings.signature_mimetype = signature_mimetype
    elif request.form.get('remove_signature') == '1':
        company.settings.signature_data = None
        company.settings.signature_mimetype = None
    flash('Organization details saved.', 'success')
    return True


def _read_image_upload(field_name, image_label):
    upload = request.files.get(field_name)
    if not upload or not upload.filename:
        return True, None, None
    content = upload.stream.read(MAX_LOGO_BYTES + 1)
    if len(content) > MAX_LOGO_BYTES:
        flash(f'The {image_label} image must be 2 MB or smaller.', 'danger')
        return False, None, None
    try:
        image = Image.open(BytesIO(content))
        image_format = image.format
        width, height = image.size
        image.verify()
        mimetype = ALLOWED_LOGO_FORMATS.get(image_format)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        mimetype = None
        width = height = 0
    if not mimetype or width * height > 20_000_000:
        flash(f'Choose a valid PNG, JPEG, or WebP {image_label} image.', 'danger')
        return False, None, None
    return True, content, mimetype


def _save_appearance(settings):
    theme = request.form.get('ui_theme')
    if theme not in THEMES:
        flash('Choose one of the available color themes.', 'danger')
        return False
    ribbon_color = request.form.get('ribbon_color', '').strip()
    background_color = request.form.get('background_color', '').strip()
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', ribbon_color) or not re.fullmatch(r'#[0-9a-fA-F]{6}', background_color):
        flash('Choose valid ribbon and background colors.', 'danger')
        return False
    settings.ui_theme = theme
    settings.animations_enabled = request.form.get('animations_enabled') == 'on'
    settings.ribbon_color = ribbon_color
    settings.background_color = background_color
    flash('Appearance preferences saved.', 'success')
    return True


def _save_invoice(settings):
    try:
        settings.invoice_layout = invoice_layout_from_form(request.form)
    except ValueError as error:
        flash(str(error), 'danger')
        return False
    flash('Invoice design saved. New invoice PDFs will use this layout.', 'success')
    return True


def _save_custom_field(company_id):
    try:
        field = parse_field_definition(request.form, company_id)
        db.session.add(field)
        db.session.flush()
    except ValueError as error:
        flash(str(error), 'danger')
        return False
    flash(f'Custom field "{field.label}" added to {ENTITY_TYPES[field.entity_type].lower()} forms.', 'success')
    return True


def _save_master_values(company_id):
    value_type = request.form.get('value_type')
    name = request.form.get('name', '').strip()
    if value_type == 'unit':
        symbol = request.form.get('symbol', '').strip()
        if not name or len(name) > 50 or not symbol or len(symbol) > 20:
            flash('Enter a unit name (up to 50 characters) and symbol (up to 20 characters).', 'danger')
            return False
        if Unit.query.filter(
            Unit.company_id == company_id,
            func.lower(Unit.name) == name.lower(),
        ).first():
            flash('A unit with that name already exists.', 'danger')
            return False
        if Unit.query.filter(
            Unit.company_id == company_id,
            func.lower(Unit.symbol) == symbol.lower(),
        ).first():
            flash('A unit with that symbol already exists.', 'danger')
            return False
        db.session.add(Unit(company_id=company_id, name=name, symbol=symbol, decimal_places=2))
        flash(f'Unit "{name} ({symbol})" added to product dropdowns.', 'success')
    elif value_type == 'stock_group':
        if not name or len(name) > 100:
            flash('Enter a stock group name up to 100 characters long.', 'danger')
            return False
        if StockGroup.query.filter(
            StockGroup.company_id == company_id,
            func.lower(StockGroup.name) == name.lower(),
        ).first():
            flash('A stock group with that name already exists.', 'danger')
            return False
        db.session.add(StockGroup(company_id=company_id, name=name))
        flash(f'Stock group "{name}" added to product dropdowns.', 'success')
    else:
        abort(400)
    return True
