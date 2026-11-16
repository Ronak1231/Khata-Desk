import os
from datetime import datetime
from flask import Flask, flash, redirect, request, send_from_directory, session, url_for
from app.config import config
from app.extensions import db, login_manager, migrate, csrf
from app.utils import format_currency, format_indian_number, amount_in_words
from app.models.auth import User
from werkzeug.middleware.proxy_fix import ProxyFix


def create_app(config_name='default', test_config=None):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    if test_config:
        app.config.update(test_config)
    if (
        app.config.get('APP_ENV') == 'production'
        and not app.testing
        and app.config.get('APP_MODE') not in {'cloud', 'local', 'demo'}
    ):
        app.config['APP_MODE'] = 'cloud'
    if app.config.get('APP_ENV') == 'production' and not app.testing:
        database_url = app.config.get('DATABASE_URL') or ''
        if not database_url.startswith('postgresql+psycopg://'):
            raise RuntimeError('Production requires a configured cloud PostgreSQL DATABASE_URL.')
        if not os.environ.get('SECRET_KEY'):
            raise RuntimeError('Production requires a persistent SECRET_KEY environment variable.')
    if app.config.get('APP_ENV') == 'production':
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    icons_dir = os.path.join(app.config['BASE_DIR'], 'Icons')

    @app.get('/favicon.ico')
    def favicon():
        return send_from_directory(icons_dir, 'favicon.ico', mimetype='image/vnd.microsoft.icon')

    @app.get('/app-icon.png')
    def app_icon():
        return send_from_directory(icons_dir, 'app-icon-512.png', mimetype='image/png')

    @app.get('/manifest.json')
    def manifest():
        return send_from_directory(os.path.join(app.config['BASE_DIR'], 'app', 'static'), 'manifest.json', mimetype='application/manifest+json')

    @app.get('/sw.js')
    def service_worker():
        response = send_from_directory(os.path.join(app.config['BASE_DIR'], 'app', 'static'), 'sw.js', mimetype='application/javascript')
        response.headers['Service-Worker-Allowed'] = '/'
        return response

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.get('/health/license-api')
    def license_api_health():
        from app.services.license_client import LicenseServiceError, license_service_health

        try:
            license_service_health()
        except LicenseServiceError:
            return {'status': 'starting'}, 503
        return {'status': 'ok'}

    @app.context_processor
    def inject_app_mode():
        from flask_login import current_user
        from app.models import Company
        from app.services.phone_service import country_calling_codes, phone_form_values

        theme_name = 'ocean'
        animations_enabled = True
        ribbon_color = '#1e293b'
        background_color = '#f8fafc'
        if current_user.is_authenticated and current_user.license_id:
            company = Company.query.filter_by(license_id=current_user.license_id).first()
            if company and company.settings:
                theme_name = company.settings.ui_theme or theme_name
                animations_enabled = company.settings.animations_enabled is not False
                ribbon_color = company.settings.ribbon_color or ribbon_color
                background_color = company.settings.background_color or background_color
        return {
            'app_mode': app.config.get('APP_MODE', 'development'),
            'company_theme': theme_name,
            'animations_enabled': animations_enabled,
            'ribbon_color': ribbon_color,
            'background_color': background_color,
            'phone_country_codes': country_calling_codes(),
            'phone_form_values': phone_form_values,
        }

    if app.config.get('APP_ENV') != 'production':
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(app.config['INVOICE_FOLDER'], exist_ok=True)

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.before_request
    def validate_license_session():
        from flask_login import current_user, logout_user
        from app.services.license_client import LicenseServiceError, api_request

        if app.config.get('APP_MODE') == 'demo':
            from app.models.demo import DemoWorkspace
            from app.services.demo_service import cleanup_expired_demo_workspaces

            is_authenticated = current_user.is_authenticated
            workspace = None
            if is_authenticated and request.endpoint != 'auth.logout':
                workspace = DemoWorkspace.query.filter_by(
                    license_id=current_user.license_id
                ).first()
            expired_session = bool(
                is_authenticated
                and request.endpoint != 'auth.logout'
                and (not workspace or workspace.expires_at <= datetime.utcnow())
            )
            if expired_session:
                logout_user()
                session.clear()
                flash('Your demo workspace has expired. Start a new demo to continue.', 'info')
                is_authenticated = False
                workspace = None

            cleanup_expired_demo_workspaces()
            if expired_session and request.endpoint != 'auth.login':
                return redirect(url_for('auth.login'))
            if (
                not is_authenticated
                or request.endpoint in {'static', 'auth.logout'}
                or request.endpoint is None
            ):
                return None
            if not workspace:
                logout_user()
                session.clear()
                return redirect(url_for('auth.login'))
            return None

        if (
            not current_user.is_authenticated
            or request.endpoint in {'static', 'auth.logout'}
            or request.endpoint is None
        ):
            return None
        access_token = session.get('license_access_token')
        if not access_token:
            logout_user()
            flash('Your license session expired. Please sign in again.', 'warning')
            return redirect(url_for('auth.login'))
        try:
            result = api_request('GET', '/v1/session', access_token=access_token)
        except LicenseServiceError as error:
            logout_user()
            session.pop('license_access_token', None)
            flash(str(error), 'danger')
            return redirect(url_for('auth.login'))
        user_data = result['user']
        app_mode = app.config.get('APP_MODE')
        if app_mode in {'cloud', 'local'} and user_data.get('license_edition') != app_mode:
            logout_user()
            session.pop('license_access_token', None)
            flash('This license belongs to a different Khata Desk edition.', 'danger')
            return redirect(url_for('auth.login'))
        current_user.is_admin = user_data.get('is_admin') is True
        current_user.is_active = True
        current_user.must_change_password = user_data.get('must_change_password') is True
        db.session.commit()
        session['license_id'] = user_data['license_id']
        if (
            current_user.must_change_password
            and request.endpoint not in {'auth.change_password', 'auth.logout'}
        ):
            return redirect(url_for('auth.change_password'))
        return None

    # Register Jinja Filters
    app.jinja_env.filters['format_currency'] = format_currency
    app.jinja_env.filters['format_indian_number'] = format_indian_number
    app.jinja_env.filters['amount_in_words'] = amount_in_words

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.masters import masters_bp
    from app.routes.vouchers import vouchers_bp
    from app.routes.reports import reports_bp
    from app.routes.admin import admin_bp
    from app.routes.connections import connections_bp
    from app.routes.settings import settings_bp
    from app.routes.android_api import android_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(masters_bp)
    app.register_blueprint(vouchers_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(connections_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(android_bp)  # Android license activation API
    csrf.exempt(android_bp)              # JSON API — no CSRF token needed

    # Seed database
    from app.services.seed_service import seed_database
    with app.app_context():
        seed_database(app)

    return app
