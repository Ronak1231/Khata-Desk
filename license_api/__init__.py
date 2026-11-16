import hashlib
import os
import secrets
from base64 import urlsafe_b64encode
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import quote, urlparse

from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.flask_client import OAuth
from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import UniqueConstraint, inspect, text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

db = SQLAlchemy()
csrf = CSRFProtect()
oauth = OAuth()
limiter = Limiter(key_func=get_remote_address)
api = Blueprint('api', __name__, url_prefix='/v1')
owner = Blueprint('owner', __name__, url_prefix='/owner')


class License(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    key_ciphertext = db.Column(db.String(512), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    edition = db.Column(db.String(16), nullable=False, default='cloud')
    max_users = db.Column(db.Integer, nullable=False, default=1)
    max_devices = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Account(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, db.ForeignKey('license.id', ondelete='CASCADE'), nullable=False, index=True)
    username = db.Column(db.String(64), nullable=True)
    email = db.Column(db.String(254), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(256), nullable=True)
    session_version = db.Column(db.Integer, nullable=False, default=0)
    google_id = db.Column(db.String(128), nullable=True)
    role = db.Column(db.String(16), nullable=False, default='user')
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint('license_id', 'email', name='uq_account_license_email'),)


class Device(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    license_id = db.Column(db.Integer, db.ForeignKey('license.id', ondelete='CASCADE'), nullable=False, index=True)
    fingerprint = db.Column(db.String(64), nullable=False)
    label = db.Column(db.String(120), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    activated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint('license_id', 'fingerprint', name='uq_device_license_fingerprint'),)


class LoginTicket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    license_id = db.Column(db.Integer, db.ForeignKey('license.id', ondelete='CASCADE'), nullable=False)
    device_fingerprint = db.Column(db.String(64), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey('account.id', ondelete='CASCADE'), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    redeemed_at = db.Column(db.DateTime, nullable=True)


class OwnerLoginTicket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    owner_email = db.Column(db.String(254), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    redeemed_at = db.Column(db.DateTime, nullable=True)


def create_app(test_config=None):
    app = Flask(__name__, template_folder='templates')
    if os.environ.get('APP_ENV') == 'production' and not (test_config or {}).get('TESTING'):
        if not os.environ.get('DATABASE_URL'):
            raise RuntimeError('Production requires a configured cloud PostgreSQL DATABASE_URL.')
        if not os.environ.get('LICENSE_API_SECRET'):
            raise RuntimeError('Production requires a persistent LICENSE_API_SECRET environment variable.')
    database_url = os.environ.get('DATABASE_URL', 'sqlite:///license-api.db')
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql+psycopg://', 1)
    elif database_url.startswith('postgresql://'):
        database_url = database_url.replace('postgresql://', 'postgresql+psycopg://', 1)
    app.config.update(
        SECRET_KEY=os.environ.get('LICENSE_API_SECRET') or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        OWNER_EMAIL=os.environ.get('OWNER_EMAIL', '').strip().lower(),
        APP_URL=os.environ.get('APP_URL', '').rstrip('/'),
        GOOGLE_CLIENT_ID=os.environ.get('GOOGLE_CLIENT_ID'),
        GOOGLE_CLIENT_SECRET=os.environ.get('GOOGLE_CLIENT_SECRET'),
        RATELIMIT_STORAGE_URI=os.environ.get('RATELIMIT_STORAGE_URI', 'memory://'),
        AUTO_CREATE_TABLES=os.environ.get('AUTO_CREATE_TABLES', '').lower() == 'true',
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)
    csrf.exempt(api)
    limiter.init_app(app)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    oauth.init_app(app)
    if app.config.get('GOOGLE_CLIENT_ID') and app.config.get('GOOGLE_CLIENT_SECRET'):
        oauth.register(
            name='google',
            client_id=app.config['GOOGLE_CLIENT_ID'],
            client_secret=app.config['GOOGLE_CLIENT_SECRET'],
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
            client_kwargs={'scope': 'openid email profile'},
        )

    app.register_blueprint(api)
    app.register_blueprint(owner)

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    if app.config.get('AUTO_CREATE_TABLES'):
        with app.app_context():
            db.create_all()
            _ensure_account_username_column()
            _ensure_license_columns()
    return app


def _ensure_account_username_column():
    inspector = inspect(db.engine)
    columns = {column['name'] for column in inspector.get_columns('account')}
    if 'username' not in columns:
        db.session.execute(text('ALTER TABLE account ADD COLUMN username VARCHAR(64)'))
        db.session.commit()
    if 'session_version' not in columns:
        db.session.execute(text('ALTER TABLE account ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0'))
        db.session.commit()
    if 'must_change_password' not in columns:
        db.session.execute(text('ALTER TABLE account ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE'))
        db.session.commit()

    usernames = set()
    for account in Account.query.order_by(Account.id).all():
        if not account.username:
            base = account.email.split('@', 1)[0][:64] or f'user{account.id}'
            username = base
            suffix = 2
            while (account.license_id, username.casefold()) in usernames:
                suffix_text = f'_{suffix}'
                username = f'{base[:64 - len(suffix_text)]}{suffix_text}'
                suffix += 1
            account.username = username
        usernames.add((account.license_id, account.username.casefold()))
    db.session.commit()

    indexes = {index['name'] for index in inspect(db.engine).get_indexes('account')}
    if 'uq_account_license_username' not in indexes:
        db.session.execute(text(
            'CREATE UNIQUE INDEX IF NOT EXISTS uq_account_license_username ON account (license_id, username)'
        ))
        db.session.commit()


def _ensure_license_columns():
    columns = {column['name'] for column in inspect(db.engine).get_columns('license')}
    if 'edition' not in columns:
        db.session.execute(text(
            "ALTER TABLE license ADD COLUMN edition VARCHAR(16) NOT NULL DEFAULT 'cloud'"
        ))
    if 'key_ciphertext' not in columns:
        db.session.execute(text('ALTER TABLE license ADD COLUMN key_ciphertext VARCHAR(512)'))
    db.session.commit()


def _json_error(message, status):
    return jsonify(error=message), status


def _valid_email(email):
    if (
        not isinstance(email, str) or len(email) > 254
        or email.count('@') != 1 or any(character.isspace() for character in email)
    ):
        return False
    domain = email.rsplit('@', 1)[-1]
    return bool(domain and '.' in domain and not domain.startswith('.') and not domain.endswith('.'))


def _license_from_key(license_key):
    if not isinstance(license_key, str) or not license_key.strip():
        return None
    digest = hashlib.sha256(license_key.strip().encode('utf-8')).hexdigest()
    license_record = License.query.filter_by(key_hash=digest).first()
    if not license_record or not license_record.is_active:
        return None
    if license_record.expires_at and license_record.expires_at <= datetime.utcnow():
        return None
    return license_record


def _active_device(license_record, fingerprint):
    return Device.query.filter_by(
        license_id=license_record.id,
        fingerprint=fingerprint,
        is_active=True,
    ).first()


def _account_data(account):
    license_record = db.session.get(License, account.license_id)
    return {
        'id': account.id,
        'username': account.username or account.email.split('@', 1)[0],
        'email': account.email,
        'full_name': account.full_name,
        'license_id': account.license_id,
        'license_name': license_record.name if license_record else '',
        'license_edition': license_record.edition if license_record else 'cloud',
        'role': account.role,
        'is_admin': account.role == 'admin',
        'must_change_password': account.must_change_password,
    }


def _license_key_cipher():
    secret = current_app.config.get('SECRET_KEY')
    if not secret:
        raise RuntimeError('The license service encryption secret is not configured.')
    key = urlsafe_b64encode(hashlib.sha256(
        f'khata-desk-license-key:{secret}'.encode('utf-8')
    ).digest())
    return Fernet(key)


def _available_username(license_id, value):
    base = value[:64] or 'user'
    username = base
    suffix = 2
    while Account.query.filter_by(license_id=license_id, username=username).first():
        suffix_text = f'_{suffix}'
        username = f'{base[:64 - len(suffix_text)]}{suffix_text}'
        suffix += 1
    return username


def _issue_token(account, license_record, fingerprint):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='vyaparbook-license-session')
    return serializer.dumps({
        'account_id': account.id,
        'license_id': license_record.id,
        'device': fingerprint,
        'session_version': account.session_version,
    })


def _issue_activation_token(license_record, fingerprint):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='khata-desk-device-activation')
    return serializer.dumps({'license_id': license_record.id, 'device': fingerprint})


def _activation_identity(token, expected_fingerprint=None):
    if not isinstance(token, str) or not token:
        return None
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='khata-desk-device-activation')
    try:
        payload = serializer.loads(token, max_age=10 * 365 * 24 * 60 * 60)
    except (BadSignature, SignatureExpired):
        return None
    license_record = db.session.get(License, payload.get('license_id'))
    fingerprint = payload.get('device')
    device = _active_device(license_record, fingerprint) if license_record and isinstance(fingerprint, str) else None
    if (
        not license_record or not license_record.is_active or not device
        or (expected_fingerprint is not None and expected_fingerprint != fingerprint)
        or (license_record.edition == 'local' and expected_fingerprint != fingerprint)
        or (license_record.expires_at and license_record.expires_at <= datetime.utcnow())
    ):
        return None
    return license_record, fingerprint


def _current_admin():
    authorization = request.headers.get('Authorization', '')
    if not authorization.startswith('Bearer '):
        return None
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='vyaparbook-license-session')
    try:
        payload = serializer.loads(authorization[7:], max_age=8 * 60 * 60)
    except (BadSignature, SignatureExpired):
        return None
    account = db.session.get(Account, payload.get('account_id'))
    license_record = db.session.get(License, payload.get('license_id'))
    fingerprint = payload.get('device')
    device = _active_device(license_record, fingerprint) if license_record and fingerprint else None
    if (
        not account or not license_record
        or (license_record.edition == 'local' and not device)
        or (fingerprint and not device)
        or (
            license_record.edition == 'local'
            and request.headers.get('X-Device-Fingerprint') != fingerprint
        )
        or payload.get('session_version', 0) != account.session_version
    ):
        return None
    if account.license_id != license_record.id or not account.is_active or account.role != 'admin':
        return None
    if not license_record.is_active or (
        license_record.expires_at and license_record.expires_at <= datetime.utcnow()
    ):
        return None
    if device:
        device.last_seen_at = datetime.utcnow()
        db.session.commit()
    return account, license_record


def _current_account():
    authorization = request.headers.get('Authorization', '')
    if not authorization.startswith('Bearer '):
        return None
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='vyaparbook-license-session')
    try:
        payload = serializer.loads(authorization[7:], max_age=8 * 60 * 60)
    except (BadSignature, SignatureExpired):
        return None
    account = db.session.get(Account, payload.get('account_id'))
    license_record = db.session.get(License, payload.get('license_id'))
    fingerprint = payload.get('device')
    device = _active_device(license_record, fingerprint) if license_record and fingerprint else None
    if (
        not account or not license_record
        or (license_record.edition == 'local' and not device)
        or (fingerprint and not device)
        or (
            license_record.edition == 'local'
            and request.headers.get('X-Device-Fingerprint') != fingerprint
        )
        or account.license_id != license_record.id or not account.is_active
        or payload.get('session_version', 0) != account.session_version
        or not license_record.is_active
        or (license_record.expires_at and license_record.expires_at <= datetime.utcnow())
    ):
        return None
    if device:
        device.last_seen_at = datetime.utcnow()
        db.session.commit()
    return account, license_record


def session_required(route):
    @wraps(route)
    def wrapped(*args, **kwargs):
        identity = _current_account()
        if not identity:
            return _json_error('Your account, license, or device session is no longer active.', 401)
        request.license_account, request.license_record = identity
        return route(*args, **kwargs)
    return wrapped


def admin_required(route):
    @wraps(route)
    def wrapped(*args, **kwargs):
        identity = _current_admin()
        if not identity:
            return _json_error('An active license administrator session is required.', 403)
        request.license_admin, request.license_record = identity
        return route(*args, **kwargs)
    return wrapped


def _issue_owner_token(email):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='khata-desk-owner-session')
    return serializer.dumps({'owner_email': email})


def owner_api_required(route):
    @wraps(route)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get('Authorization', '')
        if not authorization.startswith('Bearer '):
            return _json_error('Creator sign-in is required.', 401)
        serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt='khata-desk-owner-session')
        try:
            payload = serializer.loads(authorization[7:], max_age=8 * 60 * 60)
        except (BadSignature, SignatureExpired):
            return _json_error('Creator sign-in expired. Sign in again.', 401)
        owner_email = current_app.config.get('OWNER_EMAIL')
        if not owner_email or payload.get('owner_email') != owner_email:
            return _json_error('This account is not the configured product owner.', 403)
        request.owner_email = owner_email
        return route(*args, **kwargs)
    return wrapped


@api.post('/activate')
@limiter.limit('10 per minute')
def activate_device():
    body = request.get_json(silent=True) or {}
    license_record = _license_from_key(body.get('license_key'))
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else ''
    if not license_record or len(fingerprint) != 64:
        return _json_error('Invalid license key or device fingerprint.', 400)
    expected_edition = body.get('expected_edition')
    if expected_edition in {'cloud', 'local'} and license_record.edition != expected_edition:
        requested_label = expected_edition.capitalize()
        actual_label = license_record.edition.capitalize()
        return _json_error(
            f'This is a {actual_label} license key. Enter a valid {requested_label} access key.',
            403,
        )

    device = Device.query.filter_by(license_id=license_record.id, fingerprint=fingerprint).first()
    if device and not device.is_active:
        return _json_error('This device activation was revoked by the license owner.', 403)
    if not device:
        active_devices = Device.query.filter_by(license_id=license_record.id, is_active=True).count()
        if license_record.edition == 'local' and active_devices >= license_record.max_devices:
            return _json_error('This license has reached its active device limit.', 409)
        device = Device(
            license_id=license_record.id,
            fingerprint=fingerprint,
            label=(body.get('device_label') or 'Windows PC')[:120],
        )
        db.session.add(device)
    device.last_seen_at = datetime.utcnow()
    db.session.commit()
    return jsonify(
        license_id=license_record.id,
        license_name=license_record.name,
        edition=license_record.edition,
        max_users=license_record.max_users,
        max_devices=license_record.max_devices,
        activation_token=_issue_activation_token(license_record, fingerprint),
    )


@api.post('/register')
@limiter.limit('5 per minute')
def register_account():
    body = request.get_json(silent=True) or {}
    license_record = _license_from_key(body.get('license_key'))
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else ''
    if not license_record or not _active_device(license_record, fingerprint):
        return _json_error('Activate this PC with a valid license before registering.', 403)
    return _register_first_account(license_record, fingerprint, body)


@api.post('/device-register')
@limiter.limit('5 per minute')
def register_first_device_account():
    body = request.get_json(silent=True) or {}
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else None
    identity = _activation_identity(body.get('activation_token'), fingerprint)
    if not identity:
        return _json_error('Activate this PC with a valid license before registering.', 403)
    return _register_first_account(*identity, body)


def _register_first_account(license_record, fingerprint, body):
    license_record = License.query.filter_by(id=license_record.id).with_for_update().first()
    if not isinstance(body.get('email'), str) or not isinstance(body.get('full_name'), str):
        return _json_error('Enter a valid username, email address, and name.', 400)
    email = body['email'].strip().lower()
    full_name = body['full_name'].strip()
    username_value = body.get('username')
    if username_value is not None and not isinstance(username_value, str):
        return _json_error('Enter a valid username, email address, and name.', 400)
    username = (username_value or email.split('@', 1)[0]).strip()
    password = body.get('password') or ''
    if (
        not _valid_email(email) or len(full_name) > 120 or not full_name
        or not username or len(username) > 64 or any(character.isspace() for character in username)
    ):
        return _json_error('Enter a valid username, email address, and name.', 400)
    if not isinstance(password, str) or len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
        return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
    existing = Account.query.filter_by(license_id=license_record.id, email=email).first()
    if existing:
        return _json_error('An account with this email already exists for this license.', 409)
    if Account.query.filter_by(license_id=license_record.id, username=username).first():
        return _json_error('That username is already in use for this license.', 409)
    active_users = Account.query.filter_by(license_id=license_record.id, is_active=True).count()
    if active_users:
        return _json_error('This license already has an administrator. Ask them to create your account.', 403)
    if active_users >= license_record.max_users:
        return _json_error('This license has reached its active user limit.', 409)
    account = Account(
        license_id=license_record.id,
        username=username,
        email=email,
        full_name=full_name,
        password_hash=generate_password_hash(password),
        role='admin',
        must_change_password=True,
    )
    db.session.add(account)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _json_error('An account with this email already exists for this license.', 409)
    return jsonify(user=_account_data(account), access_token=_issue_token(account, license_record, fingerprint)), 201


@api.post('/login')
@limiter.limit('10 per minute')
def login_account():
    body = request.get_json(silent=True) or {}
    license_record = _license_from_key(body.get('license_key'))
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else ''
    if not license_record or not _active_device(license_record, fingerprint):
        return _json_error('This PC is not activated for a valid license.', 403)
    return _login_account(license_record, fingerprint, body)


@api.post('/cloud-login')
@limiter.limit('10 per minute')
def cloud_login_account():
    body = request.get_json(silent=True) or {}
    email_value = body.get('email')
    password = body.get('password')
    if not isinstance(email_value, str) or not isinstance(password, str):
        return _json_error('Invalid email or password.', 401)
    account = Account.query.filter_by(email=email_value.strip().lower()).first()
    license_record = db.session.get(License, account.license_id) if account else None
    if (
        not account or not account.is_active or not account.password_hash
        or not check_password_hash(account.password_hash, password)
        or not license_record or license_record.edition != 'cloud'
        or not license_record.is_active
        or (license_record.expires_at and license_record.expires_at <= datetime.utcnow())
    ):
        return _json_error('Invalid email or password.', 401)
    return jsonify(
        user=_account_data(account),
        access_token=_issue_token(account, license_record, None),
    )


@api.post('/device-login')
@limiter.limit('10 per minute')
def device_login_account():
    body = request.get_json(silent=True) or {}
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else None
    identity = _activation_identity(body.get('activation_token'), fingerprint)
    if not identity:
        return _json_error('This PC is not activated for an active license.', 403)
    return _login_account(*identity, body)


def _login_account(license_record, fingerprint, body):
    email_value = body.get('email')
    if not isinstance(email_value, str):
        return _json_error('Invalid email or password.', 401)
    email = email_value.strip().lower()
    account = Account.query.filter_by(license_id=license_record.id, email=email).first()
    password = body.get('password')
    if (
        not account or not account.is_active or not account.password_hash
        or not isinstance(password, str) or not check_password_hash(account.password_hash, password)
    ):
        return _json_error('Invalid email or password.', 401)
    return jsonify(user=_account_data(account), access_token=_issue_token(account, license_record, fingerprint))


@api.patch('/account/password')
@session_required
def change_own_password():
    body = request.get_json(silent=True) or {}
    current_password = body.get('current_password')
    new_password = body.get('new_password')
    account = request.license_account
    if (
        not isinstance(current_password, str)
        or not account.password_hash
        or not check_password_hash(account.password_hash, current_password)
    ):
        return _json_error('The current password is incorrect.', 400)
    if (
        not isinstance(new_password, str)
        or len(new_password.encode('utf-8')) < 8
        or len(new_password.encode('utf-8')) > 72
    ):
        return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
    if new_password == current_password:
        return _json_error('Choose a new password different from the current password.', 400)
    account.password_hash = generate_password_hash(new_password)
    account.must_change_password = False
    account.session_version += 1
    db.session.commit()
    return jsonify(
        user=_account_data(account),
        access_token=_issue_token(account, request.license_record, request.headers.get('X-Device-Fingerprint')),
    )


@api.get('/session')
@session_required
def current_session():
    return jsonify(user=_account_data(request.license_account), license={
        'id': request.license_record.id,
        'name': request.license_record.name,
        'max_users': request.license_record.max_users,
        'max_devices': request.license_record.max_devices,
    })


@api.post('/registration-status')
def registration_status():
    body = request.get_json(silent=True) or {}
    fingerprint_value = body.get('device_fingerprint')
    fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else None
    identity = _activation_identity(body.get('activation_token'), fingerprint)
    if not identity:
        license_record = _license_from_key(body.get('license_key'))
        fingerprint_value = body.get('device_fingerprint')
        fingerprint = fingerprint_value.strip() if isinstance(fingerprint_value, str) else ''
        if license_record and _active_device(license_record, fingerprint):
            identity = license_record, fingerprint
    if not identity:
        return _json_error('Activate this PC with a valid license before registering.', 403)
    license_record, _fingerprint = identity
    active_users = Account.query.filter_by(license_id=license_record.id, is_active=True).count()
    return jsonify(
        registration_open=active_users == 0,
        license_name=license_record.name,
        edition=license_record.edition,
        max_users=license_record.max_users,
    )


@api.get('/users')
@admin_required
def list_users():
    accounts = Account.query.filter_by(license_id=request.license_record.id).order_by(Account.id).all()
    return jsonify(users=[_account_data(account) | {'is_active': account.is_active} for account in accounts])


@api.get('/license')
@admin_required
def license_status():
    license_record = request.license_record
    active_users = Account.query.filter_by(license_id=license_record.id, is_active=True).count()
    active_devices = Device.query.filter_by(license_id=license_record.id, is_active=True).count()
    return jsonify(
        license={
            'id': license_record.id,
            'name': license_record.name,
            'edition': license_record.edition,
            'is_active': license_record.is_active,
            'max_users': license_record.max_users,
            'active_users': active_users,
            'available_users': max(license_record.max_users - active_users, 0),
            'max_devices': license_record.max_devices if license_record.edition == 'local' else None,
            'active_devices': active_devices,
        }
    )


@api.post('/users')
@admin_required
def add_user():
    body = request.get_json(silent=True) or {}
    license_record = request.license_record
    if not isinstance(body.get('email'), str) or not isinstance(body.get('full_name'), str):
        return _json_error('Enter a valid username, email address, and name.', 400)
    email = body['email'].strip().lower()
    username_value = body.get('username')
    if username_value is not None and not isinstance(username_value, str):
        return _json_error('Enter a valid username, email address, and name.', 400)
    username = (username_value or email.split('@', 1)[0]).strip()
    full_name = body['full_name'].strip()
    password = body.get('password') or ''
    role = body.get('role', 'user')
    if (
        not _valid_email(email) or not full_name or len(full_name) > 120
        or not username or len(username) > 64 or any(character.isspace() for character in username)
    ):
        return _json_error('Enter a valid username, email address, and name.', 400)
    if not isinstance(role, str) or role not in {'admin', 'user'}:
        return _json_error('Role must be admin or user.', 400)
    if not isinstance(password, str) or len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
        return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
    if Account.query.filter_by(license_id=license_record.id, email=email).first():
        return _json_error('An account with this email already exists for this license.', 409)
    if Account.query.filter_by(license_id=license_record.id, username=username).first():
        return _json_error('That username is already in use for this license.', 409)
    if Account.query.filter_by(license_id=license_record.id, is_active=True).count() >= license_record.max_users:
        return _json_error('This license has reached its active user limit.', 409)
    account = Account(
        license_id=license_record.id,
        username=username,
        email=email,
        full_name=full_name,
        password_hash=generate_password_hash(password),
        role=role,
    )
    db.session.add(account)
    db.session.commit()
    return jsonify(user=_account_data(account)), 201


@api.patch('/users/<int:account_id>')
@admin_required
def update_user(account_id):
    account = db.session.get(Account, account_id)
    if not account or account.license_id != request.license_record.id:
        return _json_error('User not found for this license.', 404)
    if account.role == 'admin':
        return _json_error('The license administrator cannot be changed here.', 403)
    body = request.get_json(silent=True) or {}
    if 'is_active' not in body and 'password' not in body:
        return _json_error('Provide an account status or a new password.', 400)
    if 'is_active' in body:
        if not isinstance(body['is_active'], bool):
            return _json_error('Account status must be true or false.', 400)
        if body['is_active'] and not account.is_active:
            active_users = Account.query.filter_by(license_id=request.license_record.id, is_active=True).count()
            if active_users >= request.license_record.max_users:
                return _json_error('This license has reached its active user limit.', 409)
        account.is_active = body['is_active']
    if 'password' in body:
        password = body['password']
        if not isinstance(password, str) or len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
            return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
        account.password_hash = generate_password_hash(password)
        account.session_version += 1
    db.session.commit()
    return jsonify(user=_account_data(account) | {'is_active': account.is_active})


@api.delete('/users/<int:account_id>')
@admin_required
def delete_user(account_id):
    account = db.session.get(Account, account_id)
    if not account or account.license_id != request.license_record.id:
        return _json_error('User not found for this license.', 404)
    if account.role == 'admin':
        return _json_error('The license administrator cannot be deleted here.', 403)
    db.session.delete(account)
    db.session.commit()
    return {'status': 'deleted'}


@api.get('/google/start')
@limiter.limit('10 per minute')
def google_start():
    if not current_app.config.get('GOOGLE_CLIENT_ID') or not current_app.config.get('GOOGLE_CLIENT_SECRET'):
        return _json_error('Google sign-in is not configured on the license service.', 503)
    license_record = _license_from_key(request.args.get('license_key'))
    fingerprint = request.args.get('device_fingerprint', '')
    device = _active_device(license_record, fingerprint) if license_record else None
    return_to = request.args.get('return_to', '')
    parsed = urlparse(return_to)
    if not license_record or not device or parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost'} or parsed.path != '/auth/google/complete':
        return _json_error('Invalid license, activated device, or local callback.', 400)
    session['google_login_data'] = {
        'license_id': license_record.id,
        'device_fingerprint': fingerprint,
        'return_to': return_to,
        'local_state': request.args.get('state', ''),
    }
    google = oauth.create_client('google')
    return google.authorize_redirect(url_for('api.google_callback', _external=True))


@api.get('/device-google/start')
@limiter.limit('10 per minute')
def device_google_start():
    if not current_app.config.get('GOOGLE_CLIENT_ID') or not current_app.config.get('GOOGLE_CLIENT_SECRET'):
        return _json_error('Google sign-in is not configured on the license service.', 503)
    identity = _activation_identity(
        request.args.get('activation_token'),
        request.args.get('device_fingerprint'),
    )
    return_to = request.args.get('return_to', '')
    parsed = urlparse(return_to)
    configured_app = urlparse(current_app.config.get('APP_URL', ''))
    allowed_cloud_callback = (
        parsed.scheme == 'https'
        and configured_app.scheme == 'https'
        and parsed.netloc == configured_app.netloc
        and parsed.path == '/auth/google/complete'
    )
    allowed_local_callback = (
        parsed.scheme == 'http'
        and parsed.hostname in {'127.0.0.1', 'localhost'}
        and parsed.path == '/auth/google/complete'
    )
    if not identity or not (allowed_cloud_callback or allowed_local_callback):
        return _json_error('Invalid activation or sign-in callback.', 400)
    license_record, fingerprint = identity
    session['google_login_data'] = {
        'license_id': license_record.id,
        'device_fingerprint': fingerprint,
        'return_to': return_to,
        'local_state': request.args.get('state', ''),
    }
    google = oauth.create_client('google')
    return google.authorize_redirect(url_for('api.google_callback', _external=True))


@api.get('/cloud-google/start')
@limiter.limit('10 per minute')
def cloud_google_start():
    if not current_app.config.get('GOOGLE_CLIENT_ID') or not current_app.config.get('GOOGLE_CLIENT_SECRET'):
        return _json_error('Google sign-in is not configured on the license service.', 503)
    return_to = request.args.get('return_to', '')
    parsed = urlparse(return_to)
    configured_app = urlparse(current_app.config.get('APP_URL', ''))
    if not (
        parsed.scheme == 'https'
        and configured_app.scheme == 'https'
        and parsed.netloc == configured_app.netloc
        and parsed.path == '/auth/google/complete'
    ):
        return _json_error('Invalid cloud sign-in callback.', 400)
    session['google_login_data'] = {
        'cloud_only': True,
        'return_to': return_to,
        'local_state': request.args.get('state', ''),
    }
    google = oauth.create_client('google')
    return google.authorize_redirect(url_for('api.google_callback', _external=True))


@api.get('/google/callback')
def google_callback():
    login_data = session.pop('google_login_data', None)
    if not login_data:
        return _json_error('The Google sign-in session expired. Try again.', 400)
    try:
        google = oauth.create_client('google')
        token = google.authorize_access_token()
        claims = token.get('userinfo') or google.userinfo()
    except OAuthError:
        return _json_error('Google sign-in could not be completed.', 401)
    email = (claims.get('email') or '').strip().lower()
    google_id = claims.get('sub')
    if not email or not google_id or claims.get('email_verified') is not True:
        return _json_error('Google did not provide a verified email address.', 401)
    fingerprint = login_data.get('device_fingerprint')
    if login_data.get('cloud_only'):
        accounts = Account.query.filter_by(email=email).all()
        account = next(
            (
                candidate for candidate in accounts
                if db.session.get(License, candidate.license_id)
                and db.session.get(License, candidate.license_id).edition == 'cloud'
            ),
            None,
        )
        license_record = db.session.get(License, account.license_id) if account else None
        if not account or not license_record or license_record.edition != 'cloud':
            return _json_error('An administrator must create your cloud account before you can sign in.', 403)
        if not license_record.is_active or (
            license_record.expires_at and license_record.expires_at <= datetime.utcnow()
        ):
            return _json_error('This cloud license is no longer active.', 403)
    else:
        license_record = db.session.get(License, login_data.get('license_id'))
        device = _active_device(license_record, fingerprint) if license_record else None
        if not license_record or not license_record.is_active or not device:
            return _json_error('This license or PC activation is no longer active.', 403)
        account = Account.query.filter_by(
            license_id=license_record.id,
            email=email,
        ).first()
    if account and account.google_id and account.google_id != google_id:
        return _json_error('This email is linked to another Google identity.', 409)
    if not account:
        if login_data.get('cloud_only'):
            return _json_error('An administrator must create your cloud account before you can sign in.', 403)
        active_users = Account.query.filter_by(license_id=license_record.id, is_active=True).count()
        if active_users:
            return _json_error('An administrator must create your account before you can sign in.', 403)
        if active_users >= license_record.max_users:
            return _json_error('This license has reached its active user limit.', 409)
        account = Account(
            license_id=license_record.id,
            username=_available_username(license_record.id, email.split('@', 1)[0]),
            email=email,
            full_name=(claims.get('name') or email.split('@', 1)[0])[:120],
            google_id=google_id,
            role='admin' if active_users == 0 else 'user',
        )
        db.session.add(account)
    else:
        account.google_id = google_id
    db.session.flush()
    code = secrets.token_urlsafe(32)
    ticket = LoginTicket(
        code_hash=hashlib.sha256(code.encode('utf-8')).hexdigest(),
        license_id=license_record.id,
        device_fingerprint=fingerprint or 'cloud',
        account_id=account.id,
        expires_at=datetime.utcnow() + timedelta(minutes=2),
    )
    db.session.add(ticket)
    db.session.commit()
    callback = login_data['return_to']
    separator = '&' if '?' in callback else '?'
    return redirect(f'{callback}{separator}ticket={code}&state={login_data["local_state"]}')


@api.post('/google/exchange')
def google_exchange():
    body = request.get_json(silent=True) or {}
    code = body.get('ticket') or ''
    fingerprint = (body.get('device_fingerprint') or '').strip()
    code_hash = hashlib.sha256(code.encode('utf-8')).hexdigest()
    ticket = LoginTicket.query.filter_by(code_hash=code_hash).first()
    if ticket and ticket.device_fingerprint not in {fingerprint, 'cloud'}:
        ticket = None
    if not ticket or ticket.redeemed_at or ticket.expires_at <= datetime.utcnow():
        return _json_error('The Google sign-in ticket is invalid or expired.', 401)
    ticket.redeemed_at = datetime.utcnow()
    account = db.session.get(Account, ticket.account_id)
    license_record = db.session.get(License, ticket.license_id)
    cloud_ticket = ticket.device_fingerprint == 'cloud' if ticket else False
    device = _active_device(license_record, fingerprint) if license_record and not cloud_ticket else None
    if (
        not account or not account.is_active or not license_record or not license_record.is_active
        or (cloud_ticket and license_record.edition != 'cloud')
        or (not cloud_ticket and not device)
    ):
        db.session.commit()
        return _json_error('This user, license, or PC activation is no longer active.', 403)
    db.session.commit()
    return jsonify(
        user=_account_data(account),
        access_token=_issue_token(account, license_record, None if cloud_ticket else fingerprint),
    )


def _owner_license_data(license_record):
    devices = Device.query.filter_by(license_id=license_record.id).order_by(Device.activated_at.desc()).all()
    return {
        'id': license_record.id,
        'name': license_record.name,
        'edition': license_record.edition,
        'is_active': license_record.is_active,
        'max_users': license_record.max_users,
        'max_devices': license_record.max_devices if license_record.edition == 'local' else None,
        'has_recoverable_key': bool(license_record.key_ciphertext),
        'created_at': license_record.created_at.isoformat(),
        'active_users': Account.query.filter_by(license_id=license_record.id, is_active=True).count(),
        'devices': [{
            'id': device.id,
            'label': device.label,
            'is_active': device.is_active,
            'last_seen_at': device.last_seen_at.isoformat(),
        } for device in devices],
    }


def _owner_account_data(account):
    return _account_data(account) | {'is_active': account.is_active}


@api.post('/owner/token')
def exchange_owner_ticket():
    body = request.get_json(silent=True) or {}
    ticket_code = (body.get('ticket') or '').strip()
    digest = hashlib.sha256(ticket_code.encode('utf-8')).hexdigest()
    ticket = OwnerLoginTicket.query.filter_by(code_hash=digest).first()
    if not ticket or ticket.redeemed_at or ticket.expires_at <= datetime.utcnow():
        return _json_error('Creator sign-in ticket is invalid or expired.', 401)
    if ticket.owner_email != current_app.config.get('OWNER_EMAIL'):
        return _json_error('This account is not the configured product owner.', 403)
    ticket.redeemed_at = datetime.utcnow()
    db.session.commit()
    return jsonify(access_token=_issue_owner_token(ticket.owner_email))


@api.get('/owner/licenses')
@owner_api_required
def owner_list_licenses():
    licenses = License.query.order_by(License.created_at.desc()).all()
    return jsonify(licenses=[_owner_license_data(item) for item in licenses])


@api.post('/owner/licenses')
@owner_api_required
def owner_create_license():
    body = request.get_json(silent=True) or {}
    name = (body.get('name') or '').strip()[:120]
    edition = body.get('edition', 'cloud')
    try:
        max_users = int(body.get('max_users', 1))
        max_devices = int(body.get('max_devices', 1)) if edition == 'local' else 0
    except (TypeError, ValueError):
        return _json_error('User and PC limits must be whole numbers.', 400)
    if (
        not name or edition not in {'cloud', 'local'}
        or not 1 <= max_users <= 10000
        or (edition == 'local' and not 1 <= max_devices <= 1000)
    ):
        return _json_error('Enter a name, valid edition, and valid user/PC limits.', 400)
    license_key = f'KD-{secrets.token_urlsafe(24)}'
    license_record = License(
        key_hash=hashlib.sha256(license_key.encode('utf-8')).hexdigest(),
        key_ciphertext=_license_key_cipher().encrypt(license_key.encode('utf-8')).decode('ascii'),
        name=name,
        edition=edition,
        max_users=max_users,
        max_devices=max_devices,
    )
    db.session.add(license_record)
    db.session.commit()
    return jsonify(license=_owner_license_data(license_record), license_key=license_key), 201


@api.get('/owner/licenses/<int:license_id>/key')
@owner_api_required
def owner_get_license_key(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    if not license_record.key_ciphertext:
        return _json_error(
            'This older license key cannot be recovered because only its secure hash was stored. Replace the key to view a new one.',
            409,
        )
    try:
        license_key = _license_key_cipher().decrypt(
            license_record.key_ciphertext.encode('ascii')
        ).decode('utf-8')
    except (InvalidToken, ValueError, UnicodeDecodeError):
        return _json_error('The saved license key cannot be decrypted. Check the license service secret.', 500)
    return jsonify(license_key=license_key)


@api.post('/owner/licenses/<int:license_id>/key/rotate')
@owner_api_required
def owner_rotate_license_key(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    license_key = f'KD-{secrets.token_urlsafe(24)}'
    license_record.key_hash = hashlib.sha256(license_key.encode('utf-8')).hexdigest()
    license_record.key_ciphertext = _license_key_cipher().encrypt(
        license_key.encode('utf-8')
    ).decode('ascii')
    db.session.commit()
    return jsonify(license_key=license_key)


@api.patch('/owner/licenses/<int:license_id>')
@owner_api_required
def owner_update_license(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    body = request.get_json(silent=True) or {}
    action = body.get('action')
    if action == 'toggle':
        license_record.is_active = not license_record.is_active
    elif action == 'limits':
        try:
            max_users = int(body.get('max_users', 0))
        except (TypeError, ValueError):
            return _json_error('User limits must be whole numbers.', 400)
        if not 1 <= max_users <= 10000:
            return _json_error('Enter a valid positive user limit.', 400)
        license_record.max_users = max_users
        if license_record.edition == 'local':
            try:
                max_devices = int(body.get('max_devices', 0))
            except (TypeError, ValueError):
                return _json_error('PC limits must be whole numbers.', 400)
            if not 1 <= max_devices <= 1000:
                return _json_error('Enter a valid positive PC limit.', 400)
            license_record.max_devices = max_devices
    else:
        return _json_error('Unsupported license action.', 400)
    db.session.commit()
    return jsonify(license=_owner_license_data(license_record))


@api.delete('/owner/licenses/<int:license_id>')
@owner_api_required
def owner_delete_license(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    LoginTicket.query.filter_by(license_id=license_id).delete()
    Device.query.filter_by(license_id=license_id).delete()
    Account.query.filter_by(license_id=license_id).delete()
    db.session.delete(license_record)
    db.session.commit()
    return {'status': 'deleted'}


@api.delete('/owner/licenses/<int:license_id>/devices/<int:device_id>')
@owner_api_required
def owner_release_device(license_id, device_id):
    device = Device.query.filter_by(id=device_id, license_id=license_id).first()
    if not device:
        return _json_error('Device not found for this license.', 404)
    db.session.delete(device)
    db.session.commit()
    return {'status': 'released'}


@api.get('/owner/licenses/<int:license_id>/users')
@owner_api_required
def owner_list_users(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    accounts = Account.query.filter_by(license_id=license_id).order_by(Account.id).all()
    return jsonify(users=[_owner_account_data(account) for account in accounts])


@api.post('/owner/licenses/<int:license_id>/users')
@owner_api_required
def owner_add_user(license_id):
    license_record = db.session.get(License, license_id)
    if not license_record:
        return _json_error('License not found.', 404)
    body = request.get_json(silent=True) or {}
    if not all(isinstance(body.get(field), str) for field in ('email', 'username', 'full_name')):
        return _json_error('Enter a valid username, email address, and name.', 400)
    email = body['email'].strip().lower()
    username = body['username'].strip()
    full_name = body['full_name'].strip()
    password = body.get('password') or ''
    role = body.get('role', 'user')
    if (
        not _valid_email(email)
        or not username or len(username) > 64 or any(character.isspace() for character in username)
        or not full_name or len(full_name) > 120
    ):
        return _json_error('Enter a valid username, email address, and name.', 400)
    if not isinstance(role, str) or role not in {'admin', 'user'}:
        return _json_error('Role must be admin or user.', 400)
    if not isinstance(password, str) or len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
        return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
    if Account.query.filter_by(license_id=license_id, email=email).first():
        return _json_error('An account with this email already exists for this license.', 409)
    if Account.query.filter_by(license_id=license_id, username=username).first():
        return _json_error('That username is already in use for this license.', 409)
    active_users = Account.query.filter_by(license_id=license_id, is_active=True).count()
    if active_users >= license_record.max_users:
        return _json_error('This license has reached its active user limit.', 409)
    account = Account(
        license_id=license_id,
        username=username,
        email=email,
        full_name=full_name,
        password_hash=generate_password_hash(password),
        role=role,
    )
    db.session.add(account)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _json_error('An account with this email or username already exists for this license.', 409)
    return jsonify(user=_owner_account_data(account)), 201


@api.patch('/owner/licenses/<int:license_id>/users/<int:account_id>')
@owner_api_required
def owner_update_user(license_id, account_id):
    account = Account.query.filter_by(id=account_id, license_id=license_id).first()
    if not account:
        return _json_error('User not found for this license.', 404)
    body = request.get_json(silent=True) or {}
    if not any(key in body for key in ('is_active', 'password', 'role')):
        return _json_error('Provide a status, password, or role change.', 400)
    if 'is_active' in body:
        if not isinstance(body['is_active'], bool):
            return _json_error('Account status must be true or false.', 400)
        if account.role == 'admin' and account.is_active and not body['is_active']:
            admins = Account.query.filter_by(license_id=license_id, role='admin', is_active=True).count()
            if admins <= 1:
                return _json_error('A license must retain at least one active administrator.', 409)
        if body['is_active'] and not account.is_active:
            active_users = Account.query.filter_by(license_id=license_id, is_active=True).count()
            license_record = db.session.get(License, license_id)
            if active_users >= license_record.max_users:
                return _json_error('This license has reached its active user limit.', 409)
        account.is_active = body['is_active']
    if 'role' in body:
        if not isinstance(body['role'], str) or body['role'] not in {'admin', 'user'}:
            return _json_error('Role must be admin or user.', 400)
        if account.role == 'admin' and account.is_active and body['role'] != 'admin':
            admins = Account.query.filter_by(license_id=license_id, role='admin', is_active=True).count()
            if admins <= 1:
                return _json_error('A license must retain at least one active administrator.', 409)
        account.role = body['role']
    if 'password' in body:
        password = body['password']
        if not isinstance(password, str) or len(password.encode('utf-8')) < 8 or len(password.encode('utf-8')) > 72:
            return _json_error('Password must be at least 8 characters and no more than 72 bytes.', 400)
        account.password_hash = generate_password_hash(password)
        account.session_version += 1
    db.session.commit()
    return jsonify(user=_owner_account_data(account))


@api.delete('/owner/licenses/<int:license_id>/users/<int:account_id>')
@owner_api_required
def owner_delete_user(license_id, account_id):
    account = Account.query.filter_by(id=account_id, license_id=license_id).first()
    if not account:
        return _json_error('User not found for this license.', 404)
    if account.role == 'admin' and account.is_active:
        admins = Account.query.filter_by(license_id=license_id, role='admin', is_active=True).count()
        if admins <= 1:
            return _json_error('A license must retain at least one active administrator.', 409)
    db.session.delete(account)
    db.session.commit()
    return {'status': 'deleted'}


@owner.get('/login')
def owner_login():
    return 'License management is available in the Khata Desk License Manager desktop app.', 410


@owner.get('/desktop/start')
@limiter.limit('10 per minute')
def owner_desktop_start():
    if not current_app.config.get('GOOGLE_CLIENT_ID') or not current_app.config.get('GOOGLE_CLIENT_SECRET'):
        return 'Google sign-in is not configured on the license service.', 503
    try:
        port = int(request.args.get('port', '0'))
    except ValueError:
        return 'Invalid desktop callback port.', 400
    state = request.args.get('state', '')
    if not 1024 <= port <= 65535 or len(state) < 32 or len(state) > 128:
        return 'Invalid desktop sign-in request.', 400
    session['owner_desktop_login'] = {'port': port, 'state': state}
    google = oauth.create_client('google')
    return google.authorize_redirect(url_for('owner.owner_callback', _external=True))


@owner.get('/callback')
def owner_callback():
    desktop_login = session.pop('owner_desktop_login', None)
    if not desktop_login:
        return 'Invalid owner sign-in session.', 400
    try:
        google = oauth.create_client('google')
        token = google.authorize_access_token()
        claims = token.get('userinfo') or google.userinfo()
    except OAuthError:
        return 'Owner sign-in failed.', 401
    email = (claims.get('email') or '').strip().lower()
    if not current_app.config.get('OWNER_EMAIL') or email != current_app.config['OWNER_EMAIL'] or claims.get('email_verified') is not True:
        return 'This Google account is not authorized as the product owner.', 403
    ticket_code = secrets.token_urlsafe(32)
    ticket = OwnerLoginTicket(
        code_hash=hashlib.sha256(ticket_code.encode('utf-8')).hexdigest(),
        owner_email=email,
        expires_at=datetime.utcnow() + timedelta(minutes=2),
    )
    db.session.add(ticket)
    db.session.commit()
    session.clear()
    callback = f'http://127.0.0.1:{desktop_login["port"]}/oauth/callback'
    return redirect(f'{callback}?ticket={quote(ticket_code)}&state={quote(desktop_login["state"])}')


@owner.get('/logout')
def owner_logout():
    session.clear()
    return 'Signed out. License management is available in the desktop app.', 200