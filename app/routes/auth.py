import secrets
from datetime import datetime
from urllib.parse import urlparse

from flask import Blueprint, current_app, render_template, redirect, url_for, flash, request, session, make_response
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models.auth import User
from app.models.demo import DemoWorkspace
from app.services.license_client import (
    LicenseServiceError,
    activate,
    api_request,
    activation_token,
    authenticate,
    device_fingerprint,
    google_login_url,
    is_mobile_client,
    license_id,
    license_key,
    registration_status,
    save_license_key,
)

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login')
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    is_demo = current_app.config.get('APP_MODE') == 'demo'
    is_mobile = is_mobile_client()
    has_activation = activation_token() or license_key() or license_id()
    if not is_demo and not has_activation and (is_mobile or current_app.config.get('APP_MODE') != 'cloud'):
        return redirect(url_for('auth.activate_license'))
    registration_open = False
    activation_required = False
    if not is_demo and (activation_token() or license_key()) and not (
        current_app.config.get('APP_MODE') == 'cloud' and not is_mobile
    ):
        try:
            registration_open = registration_status()['registration_open']
        except LicenseServiceError as error:
            flash(str(error), 'warning')
            activation_required = error.status_code == 403
    return render_template(
        'auth/login.html',
        registration_open=registration_open,
        activation_required=activation_required,
        is_mobile=is_mobile,
        is_cloud=current_app.config.get('APP_MODE') == 'cloud' and not is_mobile,
        is_demo=is_demo,
        demo_login_id=current_app.config.get('DEMO_LOGIN_ID', 'admin'),
        demo_login_password=current_app.config.get('DEMO_LOGIN_PASSWORD', 'Admin@123'),
    )


@auth_bp.route('/login', methods=['POST'])
def login_submit():
    if current_app.config.get('APP_MODE') == 'demo':
        return redirect(url_for('auth.login'))
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    is_mobile = is_mobile_client()
    has_activation = activation_token() or license_key() or license_id()
    if not has_activation and (is_mobile or current_app.config.get('APP_MODE') != 'cloud'):
        return redirect(url_for('auth.activate_license'))
    try:
        result = authenticate('/v1/login', {'email': email, 'password': password})
        _complete_login(result, remember=bool(request.form.get('remember')))
        if current_user.must_change_password:
            return redirect(url_for('auth.change_password'))
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return redirect(url_for('auth.login', next=request.args.get('next')))


@auth_bp.route('/demo', methods=['POST'])
def demo_login():
    if current_app.config.get('APP_MODE') != 'demo':
        return redirect(url_for('auth.login'))
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    demo_login_id = current_app.config.get('DEMO_LOGIN_ID', 'admin')
    demo_login_password = current_app.config.get('DEMO_LOGIN_PASSWORD', 'Admin@123')
    supplied_login_id = request.form.get('username', '').strip()
    supplied_password = request.form.get('password', '')
    if not (
        secrets.compare_digest(supplied_login_id.encode('utf-8'), demo_login_id.encode('utf-8'))
        and secrets.compare_digest(supplied_password.encode('utf-8'), demo_login_password.encode('utf-8'))
    ):
        flash('Use the demo admin ID and password shown above.', 'danger')
        return redirect(url_for('auth.login', next=request.form.get('next', '')))

    from app.services.demo_service import create_demo_workspace

    workspace_id = session.get('demo_workspace_id')
    workspace = DemoWorkspace.query.filter(
        DemoWorkspace.license_id == workspace_id,
        DemoWorkspace.expires_at > datetime.utcnow(),
    ).first() if workspace_id else None
    if workspace:
        user = User.query.filter_by(license_id=workspace.license_id).first()
        if user is None:
            db.session.delete(workspace)
            db.session.commit()
            workspace = None
    if workspace is None:
        workspace, user = create_demo_workspace()
    login_user(user)
    session.permanent = True
    session['demo_workspace_id'] = workspace.license_id
    return redirect(_safe_next_url(request.form.get('next')) or url_for('dashboard.index'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if not (activation_token() or license_key()):
        return redirect(url_for('auth.activate_license'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')

        if not full_name or len(full_name) > 120:
            flash('Enter your name (up to 120 characters).', 'danger')
        elif not username or len(username) > 64:
            flash('Enter a username (up to 64 characters).', 'danger')
        elif len(email) > 254 or '@' not in email or '.' not in email.rsplit('@', 1)[-1]:
            flash('Enter a valid email address.', 'danger')
        elif len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
            flash('Password must be at least 8 characters and no more than 72 bytes.', 'danger')
        elif password != password_confirm:
            flash('The passwords do not match.', 'danger')
        else:
            try:
                result = authenticate('/v1/register', {
                    'username': username,
                    'email': email,
                    'full_name': full_name,
                    'password': password,
                })
                _complete_login(result)
                flash('Your account is ready.', 'success')
                return redirect(_safe_next_url(request.form.get('next')) or url_for('dashboard.index'))
            except LicenseServiceError as error:
                flash(str(error), 'danger')

        return redirect(url_for('auth.register', next=request.form.get('next')))

    try:
        status = registration_status()
    except LicenseServiceError as error:
        if (
            error.status_code == 403
            and current_app.config.get('APP_MODE') == 'cloud'
            and not is_mobile_client()
        ):
            for key in (
                'activation_token',
                'legacy_license_key',
                'license_id',
                'device_fingerprint',
            ):
                session.pop(key, None)
            response = make_response(redirect(url_for('auth.activate_license')))
            for cookie_name in (
                'khata_activation_token',
                'khata_license_key',
                'khata_license_id',
                'khata_device_fingerprint',
            ):
                response.delete_cookie(
                    cookie_name,
                    path='/',
                    secure=current_app.config.get('SESSION_COOKIE_SECURE', False),
                    httponly=True,
                    samesite='Lax',
                )
            return response
        flash(str(error), 'danger')
        return redirect(url_for('auth.login'))
    if not status['registration_open']:
        flash('This license is already set up. Ask its administrator to create your account.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', next_url=request.args.get('next', ''))


@auth_bp.route('/activate', methods=['GET', 'POST'])
def activate_license():
    is_mobile = is_mobile_client()
    if request.method == 'POST':
        entered_key = request.form.get('license_key', '').strip()
        fingerprint = request.form.get('device_fingerprint', '').strip()
        label = request.form.get('device_label', '').strip() or ('Android Phone' if is_mobile else None)
        if current_app.config.get('APP_MODE') == 'local' and not is_mobile:
            fingerprint = device_fingerprint()
        if fingerprint and (
            len(fingerprint) != 64
            or any(character not in '0123456789abcdef' for character in fingerprint.lower())
        ):
            device_term = 'phone' if is_mobile else 'browser' if current_app.config.get('APP_MODE') == 'cloud' else 'PC'
            flash(f'Could not verify this {device_term}. Refresh the page and try again.', 'danger')
            return render_template(
                'auth/activate.html',
                is_mobile=is_mobile,
                is_cloud=current_app.config.get('APP_MODE') == 'cloud' and not is_mobile,
            )
        try:
            expected_edition = current_app.config.get('APP_MODE')
            if expected_edition in {'cloud', 'local'}:
                activation_result = activate(
                    entered_key,
                    fingerprint,
                    expected_edition=expected_edition,
                    label=label,
                )
            else:
                activation_result = activate(entered_key, fingerprint, label=label) if fingerprint else activate(entered_key, label=label)
            _check_license_edition(activation_result.get('edition'))
            if fingerprint:
                session['device_fingerprint'] = fingerprint
            session['legacy_license_key'] = entered_key
            save_license_key(entered_key, activation_result)
            device_term = (
                'Android phone' if is_mobile
                else 'Cloud license' if current_app.config.get('APP_MODE') == 'cloud'
                else 'PC'
            )
            flash(f'{device_term} is activated for the license.', 'success')
            # Check if registration is open for this newly activated license
            status = registration_status()
            redirect_target = url_for('auth.register') if status.get('registration_open') else url_for('auth.login')
            response = make_response(redirect(redirect_target))
            token = activation_result.get('activation_token', '')
            lic_id = str(activation_result.get('license_id', ''))
            cookie_options = {
                'max_age': 315360000,
                'httponly': True,
                'secure': current_app.config.get('SESSION_COOKIE_SECURE', False),
                'samesite': 'Lax',
            }
            response.set_cookie('khata_activation_token', token, **cookie_options)
            response.set_cookie('khata_license_key', entered_key, **cookie_options)
            response.set_cookie('khata_license_id', lic_id, **cookie_options)
            if fingerprint:
                response.set_cookie('khata_device_fingerprint', fingerprint, **cookie_options)
            if is_mobile:
                response.set_cookie('khata_is_android', '1', **cookie_options)
            return response
        except LicenseServiceError as error:
            flash(str(error), 'danger')
    return render_template(
        'auth/activate.html',
        is_mobile=is_mobile,
        is_cloud=current_app.config.get('APP_MODE') == 'cloud' and not is_mobile,
    )


@auth_bp.route('/google-login')
def google_login():
    is_mobile = is_mobile_client()
    has_activation = activation_token() or license_key() or license_id()
    if not has_activation and (is_mobile or current_app.config.get('APP_MODE') != 'cloud'):
        return redirect(url_for('auth.activate_license'))
    cloud_account_login = False
    if current_app.config.get('APP_MODE') == 'cloud' and activation_token():
        try:
            cloud_account_login = not registration_status()['registration_open']
        except LicenseServiceError:
            cloud_account_login = True
    login_state = secrets.token_urlsafe(24)
    session['google_login_state'] = login_state
    session['login_next'] = request.args.get('next')
    callback_url = url_for('auth.google_complete', _external=True)
    try:
        return redirect(google_login_url(callback_url, login_state, cloud_account_login))
    except LicenseServiceError as error:
        flash(str(error), 'danger')
        return redirect(url_for('auth.login'))


@auth_bp.route('/google/complete')
def google_complete():
    expected_state = session.pop('google_login_state', None)
    supplied_state = request.args.get('state')
    ticket = request.args.get('ticket')
    if not expected_state or not supplied_state or not secrets.compare_digest(expected_state, supplied_state) or not ticket:
        flash('Google sign-in could not be verified. Please try again.', 'danger')
        return redirect(url_for('auth.login'))
    try:
        result = api_request('/v1/google/exchange', {
            'ticket': ticket,
            'device_fingerprint': device_fingerprint(),
        })
        _complete_login(result, remember=True)
    except LicenseServiceError as error:
        flash(str(error), 'danger')
        return redirect(url_for('auth.login'))
    if current_user.must_change_password:
        return redirect(url_for('auth.change_password'))
    next_page = session.pop('login_next', None)
    return redirect(_safe_next_url(next_page) or url_for('dashboard.index'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirmation = request.form.get('new_password_confirm', '')
        if len(new_password.encode('utf-8')) < 8 or len(new_password.encode('utf-8')) > 72:
            flash('Password must be at least 8 characters and no more than 72 bytes.', 'danger')
        elif new_password != confirmation:
            flash('The passwords do not match.', 'danger')
        else:
            try:
                result = api_request(
                    'PATCH',
                    '/v1/account/password',
                    {'current_password': current_password, 'new_password': new_password},
                    access_token=session.get('license_access_token'),
                )
                session['license_access_token'] = result['access_token']
                current_user.must_change_password = False
                db.session.commit()
                flash('Your password has been changed.', 'success')
                return redirect(_safe_next_url(session.pop('login_next', None)) or url_for('dashboard.index'))
            except LicenseServiceError as error:
                flash(str(error), 'danger')
    return render_template('auth/change_password.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    session.pop('license_access_token', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


def _complete_login(result, remember=False):
    account_data = result['user']
    _check_license_edition(account_data.get('license_edition'))
    email = account_data['email'].strip().lower()
    license_id = account_data.get('license_id') or session.get('license_id')
    if not license_id:
        raise LicenseServiceError('The license service did not identify this account license.')
    user = User.query.filter_by(email=email, license_id=license_id).first()
    if user is None:
        username = _unique_username(email)
        user = User(
            username=username,
            email=email,
            license_id=license_id,
            full_name=account_data['full_name'],
            password_hash=None,
        )
        db.session.add(user)
    user.license_id = license_id
    user.full_name = account_data['full_name']
    user.is_admin = account_data.get('is_admin') is True
    user.is_active = True
    user.must_change_password = account_data.get('must_change_password') is True
    try:
        from app.services.seed_service import ensure_license_company
        ensure_license_company(license_id, account_data.get('license_name'))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise LicenseServiceError('Could not create the local account profile. Contact support.')
    login_user(user, remember=remember)
    session.permanent = True
    session['license_id'] = license_id
    session['license_access_token'] = result['access_token']


def _check_license_edition(edition):
    required_edition = current_app.config.get('APP_MODE')
    if required_edition in {'cloud', 'local'} and edition != required_edition:
        if required_edition == 'cloud':
            raise LicenseServiceError('This is not a Cloud access key. Enter a valid Cloud access key.')
        raise LicenseServiceError('This is not a Local access key. Enter a valid Local access key.')


def _safe_next_url(target):
    parsed_target = urlparse(target or '')
    if parsed_target.scheme or parsed_target.netloc or not parsed_target.path.startswith('/'):
        return None
    return target


def _unique_username(email):
    base_username = email.split('@', 1)[0][:64]
    username = base_username
    suffix = 2
    while User.query.filter_by(username=username).first():
        suffix_text = f'_{suffix}'
        username = f'{base_username[:64 - len(suffix_text)]}{suffix_text}'
        suffix += 1
    return username
