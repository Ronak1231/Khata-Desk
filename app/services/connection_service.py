import json
import os
import secrets
from urllib.parse import urlsplit

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError


class ConnectionConfigurationError(Exception):
    pass


def _paths(data_dir):
    return (
        os.path.join(data_dir, 'connections.json'),
        os.path.join(data_dir, 'connections.key'),
    )


def _cipher(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    store_path, key_path = _paths(data_dir)
    try:
        if os.path.exists(key_path):
            with open(key_path, 'rb') as key_file:
                key = key_file.read().strip()
        else:
            key = Fernet.generate_key()
            temporary_path = f'{key_path}.{secrets.token_hex(8)}.tmp'
            with open(temporary_path, 'wb') as key_file:
                key_file.write(key)
            os.replace(temporary_path, key_path)
    except OSError as error:
        raise ConnectionConfigurationError('Could not access the local database-connection settings.') from error
    try:
        return Fernet(key)
    except (TypeError, ValueError) as error:
        raise ConnectionConfigurationError('The local connection-encryption key is invalid.') from error


def _read_store(data_dir):
    store_path, _ = _paths(data_dir)
    if not os.path.exists(store_path):
        return {'active_id': None, 'connections': []}
    try:
        with open(store_path, encoding='utf-8') as store_file:
            store = json.load(store_file)
    except (OSError, ValueError) as error:
        raise ConnectionConfigurationError('Could not read the saved database connections.') from error
    if not isinstance(store, dict) or not isinstance(store.get('connections'), list):
        raise ConnectionConfigurationError('The saved database connections file has an invalid format.')
    return store


def _write_store(data_dir, store):
    store_path, _ = _paths(data_dir)
    os.makedirs(data_dir, exist_ok=True)
    temporary_path = f'{store_path}.{secrets.token_hex(8)}.tmp'
    try:
        with open(temporary_path, 'w', encoding='utf-8') as store_file:
            json.dump(store, store_file)
        os.replace(temporary_path, store_path)
    except OSError as error:
        raise ConnectionConfigurationError('Could not save the local database-connection settings.') from error
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)


def _normalize_database_url(database_url):
    if not isinstance(database_url, str) or not database_url.strip():
        raise ConnectionConfigurationError('Enter a PostgreSQL connection URL.')
    try:
        parsed = make_url(database_url.strip())
    except (TypeError, ValueError, SQLAlchemyError) as error:
        raise ConnectionConfigurationError('The database connection URL is not valid.') from error
    if parsed.drivername in {'postgres', 'postgresql'}:
        parsed = parsed.set(drivername='postgresql+psycopg')
    if parsed.drivername != 'postgresql+psycopg' or not parsed.host or not parsed.database:
        raise ConnectionConfigurationError(
            'Shared data sources must be PostgreSQL URLs with a host and database name.'
        )
    return parsed.render_as_string(hide_password=False)


def test_database_connection(database_url):
    normalized_url = _normalize_database_url(database_url)
    engine = create_engine(
        normalized_url,
        pool_pre_ping=True,
        connect_args={'connect_timeout': 8},
    )
    try:
        with engine.connect() as connection:
            connection.execute(text('SELECT 1'))
    except SQLAlchemyError as error:
        raise ConnectionConfigurationError(
            'Could not connect to PostgreSQL. Check the URL, credentials, network access, and database availability.'
        ) from error
    finally:
        engine.dispose()
    return normalized_url


def list_connections(data_dir):
    store = _read_store(data_dir)
    cipher = _cipher(data_dir)
    profiles = []
    for item in store['connections']:
        try:
            url = cipher.decrypt(item['encrypted_url'].encode('ascii')).decode('utf-8')
        except (InvalidToken, KeyError, UnicodeDecodeError) as error:
            raise ConnectionConfigurationError(
                'A saved database URL could not be decrypted. Restore its local connection key or re-enter the connection.'
            ) from error
        parsed = urlsplit(url)
        profiles.append({
            'id': item['id'],
            'name': item['name'],
            'host': parsed.hostname or '',
            'database': parsed.path.lstrip('/'),
            'is_active': item['id'] == store.get('active_id'),
        })
    return profiles


def active_database_url(data_dir):
    store = _read_store(data_dir)
    active_id = store.get('active_id')
    if not active_id:
        return None
    cipher = _cipher(data_dir)
    item = next((connection for connection in store['connections'] if connection.get('id') == active_id), None)
    if not item:
        raise ConnectionConfigurationError('The selected database profile no longer exists.')
    try:
        return cipher.decrypt(item['encrypted_url'].encode('ascii')).decode('utf-8')
    except (InvalidToken, KeyError, UnicodeDecodeError) as error:
        raise ConnectionConfigurationError('The selected database URL could not be decrypted.') from error


def add_connection(data_dir, name, database_url):
    clean_name = name.strip() if isinstance(name, str) else ''
    if not clean_name or len(clean_name) > 80:
        raise ConnectionConfigurationError('Enter a connection name of 1 to 80 characters.')
    store = _read_store(data_dir)
    if len(store['connections']) >= 10:
        raise ConnectionConfigurationError('A maximum of 10 saved shared databases is supported.')
    normalized_url = test_database_connection(database_url)
    cipher = _cipher(data_dir)
    item = {
        'id': secrets.token_urlsafe(12),
        'name': clean_name,
        'encrypted_url': cipher.encrypt(normalized_url.encode('utf-8')).decode('ascii'),
    }
    store['connections'].append(item)
    _write_store(data_dir, store)


def update_connection(data_dir, connection_id, name, database_url=None):
    clean_name = name.strip() if isinstance(name, str) else ''
    if not clean_name or len(clean_name) > 80:
        raise ConnectionConfigurationError('Enter a connection name of 1 to 80 characters.')
    store = _read_store(data_dir)
    item = next((row for row in store['connections'] if row.get('id') == connection_id), None)
    if not item:
        raise ConnectionConfigurationError('The database profile was not found.')
    if database_url and database_url.strip():
        normalized_url = test_database_connection(database_url)
        item['encrypted_url'] = _cipher(data_dir).encrypt(
            normalized_url.encode('utf-8')
        ).decode('ascii')
    item['name'] = clean_name
    _write_store(data_dir, store)


def select_connection(data_dir, connection_id):
    store = _read_store(data_dir)
    if connection_id and not any(item.get('id') == connection_id for item in store['connections']):
        raise ConnectionConfigurationError('Select a saved database profile.')
    store['active_id'] = connection_id or None
    _write_store(data_dir, store)


def delete_connection(data_dir, connection_id):
    store = _read_store(data_dir)
    item = next((row for row in store['connections'] if row.get('id') == connection_id), None)
    if not item:
        raise ConnectionConfigurationError('The database profile was not found.')
    store['connections'].remove(item)
    if store.get('active_id') == connection_id:
        store['active_id'] = None
    _write_store(data_dir, store)
