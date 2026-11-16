import os
import secrets
import sys


class Config:
    """Base configuration."""
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))
    DATA_DIR = os.path.join(
        os.environ.get('LOCALAPPDATA', os.path.expanduser('~')),
        'KhataDesk',
    ) if getattr(sys, 'frozen', False) else os.path.join(BASE_DIR, 'instance')
    if getattr(sys, 'frozen', False):
        legacy_data_dir = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'VyaparBook')
        legacy_database = os.path.join(legacy_data_dir, 'vyaparbook.db')
        current_database = os.path.join(DATA_DIR, 'vyaparbook.db')
        if os.path.isfile(legacy_database) and not os.path.exists(current_database):
            DATA_DIR = legacy_data_dir
    LICENSE_API_URL = os.environ.get(
        'LICENSE_API_URL',
        'https://khata-desk.onrender.com',
    ).rstrip('/')
    CLOUD_APP_URL = os.environ.get(
        'CLOUD_APP_URL',
        'https://khata-desk-app.onrender.com',
    ).rstrip('/')
    APP_ENV = os.environ.get('APP_ENV', 'development')
    APP_MODE = os.environ.get('APP_MODE', 'development')
    DEMO_LOGIN_ID = os.environ.get('DEMO_LOGIN_ID', 'admin')
    DEMO_LOGIN_PASSWORD = os.environ.get('DEMO_LOGIN_PASSWORD', 'Admin@123')
    LICENSE_CONFIG_PATH = os.path.join(DATA_DIR, 'license.json')

    # Database
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL and DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql+psycopg://', 1)
    elif DATABASE_URL and DATABASE_URL.startswith('postgresql://'):
        DATABASE_URL = DATABASE_URL.replace('postgresql://', 'postgresql+psycopg://', 1)
    SQLALCHEMY_DATABASE_URI = DATABASE_URL or f'sqlite:///{os.path.join(DATA_DIR, "vyaparbook.db")}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}

    # Upload
    UPLOAD_FOLDER = os.path.join(DATA_DIR, 'uploads')
    LOGO_FOLDER = os.path.join(DATA_DIR, 'logos')
    INVOICE_FOLDER = os.path.join(DATA_DIR, 'invoices')
    BACKUP_FOLDER = os.path.join(DATA_DIR, 'backups')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # Session
    PERMANENT_SESSION_LIFETIME = 315360000  # Keep a device activation for up to ten years.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = APP_ENV == 'production'

    # App settings
    APP_NAME = 'Khata Desk'
    APP_VERSION = '1.0.0'
    DEFAULT_CURRENCY = 'INR'
    DEFAULT_CURRENCY_SYMBOL = '₹'
    DECIMAL_PLACES = 2
    QUANTITY_DECIMAL_PLACES = 3

    # Indian number format
    USE_INDIAN_NUMBER_FORMAT = True


class DevelopmentConfig(Config):
    DEBUG = True
    APP_ENV = 'development'
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    DEBUG = False
    APP_ENV = 'production'
    SESSION_COOKIE_SECURE = True


class LocalConfig(Config):
    APP_ENV = 'local'
    APP_MODE = 'local'
    SESSION_COOKIE_SECURE = False


config = {
    'development': DevelopmentConfig,
    'local': LocalConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
