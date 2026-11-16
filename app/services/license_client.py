import hashlib
import json
import os
import platform
import time
import uuid
from urllib.parse import urlencode

import requests
from flask import current_app, has_request_context, request, session


class LicenseServiceError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


_RETRYABLE_POST_PATHS = {
    '/v1/activate',
    '/v1/cloud-login',
    '/v1/device-login',
    '/v1/login',
    '/v1/registration-status',
}
_RETRYABLE_STATUS_CODES = {502, 503, 504}
_MAX_LICENSE_API_ATTEMPTS = 4


def is_mobile_client():
    if not has_request_context():
        return False
    ua = request.headers.get('User-Agent', '')
    return (
        request.headers.get('X-Khata-Client') == 'Android'
        or request.cookies.get('khata_is_android') == '1'
        or 'KhataDeskMobile' in ua
        or 'Android' in ua
    )


def device_fingerprint():
    if has_request_context():
        hdr = request.headers.get('X-Device-Fingerprint') or request.cookies.get('khata_device_fingerprint')
        if hdr and len(hdr.strip()) == 64:
            return hdr.strip()
        if session.get('device_fingerprint'):
            return session['device_fingerprint']
    if current_app.config.get('APP_MODE') == 'local':
        return _hardware_fingerprint()
    return _hardware_fingerprint()


def _hardware_fingerprint():
    machine_id = ''
    if os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography') as key:
                machine_id = winreg.QueryValueEx(key, 'MachineGuid')[0]
        except OSError:
            pass
    else:
        for path in ('/etc/machine-id', '/var/lib/dbus/machine-id'):
            try:
                with open(path, encoding='utf-8') as machine_file:
                    machine_id = machine_file.read().strip()
                    if machine_id:
                        break
            except OSError:
                continue
    if not machine_id:
        machine_id = f'{platform.node()}:{uuid.getnode()}'
    return hashlib.sha256(machine_id.encode('utf-8')).hexdigest()


def device_label():
    if has_request_context():
        custom_label = request.headers.get('X-Device-Label') or request.form.get('device_label')
        if custom_label:
            return custom_label[:120]
        if is_mobile_client():
            return 'Android Phone'
    return platform.node() or 'Windows PC'


def license_key():
    if has_request_context():
        if session.get('legacy_license_key'):
            return session['legacy_license_key']
        cookie_key = request.headers.get('X-License-Key') or request.cookies.get('khata_license_key')
        if cookie_key:
            return cookie_key.strip()
    path = current_app.config['LICENSE_CONFIG_PATH']
    try:
        with open(path, encoding='utf-8') as license_file:
            return json.load(license_file).get('license_key')
    except (OSError, ValueError, TypeError):
        return None


def license_id():
    if has_request_context():
        if session.get('license_id'):
            return session['license_id']
        cookie_id = request.headers.get('X-License-Id') or request.cookies.get('khata_license_id')
        if cookie_id and str(cookie_id).strip().isdigit():
            return int(str(cookie_id).strip())
    if current_app.config.get('APP_MODE') == 'local':
        saved_license_id = _local_activation().get('license_id')
        if saved_license_id is not None:
            return saved_license_id
    path = current_app.config['LICENSE_CONFIG_PATH']
    try:
        with open(path, encoding='utf-8') as license_file:
            return json.load(license_file).get('license_id')
    except (OSError, ValueError, TypeError):
        return None


def activation_token():
    token = session.get('activation_token') if has_request_context() else None
    if not token and has_request_context():
        token = request.headers.get('X-Activation-Token') or request.cookies.get('khata_activation_token')
    if token or current_app.config.get('APP_MODE') != 'local':
        return token
    return _local_activation().get('activation_token')


def save_license_key(value, activation_result=None):
    session.permanent = True
    result = activation_result or {}
    if result.get('license_id') is not None:
        session['license_id'] = result['license_id']
    if result.get('activation_token'):
        session['activation_token'] = result['activation_token']
    if not session.get('device_fingerprint'):
        session['device_fingerprint'] = device_fingerprint()
    if current_app.config.get('APP_MODE') == 'local':
        path = current_app.config['LICENSE_CONFIG_PATH']
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            saved = {
                'license_key': value,
                'license_id': result.get('license_id'),
                'activation_token': result.get('activation_token'),
                'device_fingerprint': session['device_fingerprint'],
            }
            temporary_path = f'{path}.tmp'
            with open(temporary_path, 'w', encoding='utf-8') as license_file:
                json.dump(saved, license_file)
            os.replace(temporary_path, path)
        except OSError as error:
            raise LicenseServiceError('Could not save this PC activation locally. Check the Khata Desk app-data folder permissions.') from error


def _local_activation():
    path = current_app.config['LICENSE_CONFIG_PATH']
    try:
        with open(path, encoding='utf-8') as license_file:
            saved = json.load(license_file)
    except (OSError, ValueError, TypeError):
        return {}
    return saved if isinstance(saved, dict) else {}


def api_url(path):
    base_url = current_app.config.get('LICENSE_API_URL')
    if not base_url:
        raise LicenseServiceError('The license service URL is not configured in this build.')
    return f'{base_url}{path}'


def api_request(method, path, payload=None, access_token=None):
    headers = {'Authorization': f'Bearer {access_token}'} if access_token else {}
    if current_app.config.get('APP_MODE') == 'local' or is_mobile_client():
        headers['X-Device-Fingerprint'] = device_fingerprint()
    retryable = method.upper() == 'GET' or (
        method.upper() == 'POST' and path in _RETRYABLE_POST_PATHS
    )
    attempts = _MAX_LICENSE_API_ATTEMPTS if retryable else 1
    response = None
    for attempt in range(attempts):
        try:
            response = requests.request(
                method,
                api_url(path),
                json=payload,
                headers=headers,
                timeout=(5, 20),
            )
        except requests.RequestException as error:
            if attempt + 1 < attempts:
                time.sleep(2 * (attempt + 1))
                continue
            raise LicenseServiceError(
                'Could not connect to the license service. It may be waking up; check your internet connection and try again.'
            ) from error

        if response.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < attempts:
            time.sleep(2 * (attempt + 1))
            continue

        try:
            result = response.json()
        except ValueError as error:
            if attempt + 1 < attempts:
                time.sleep(2 * (attempt + 1))
                continue
            raise LicenseServiceError(
                'The license service is still starting or returned an invalid response. Please try again shortly.'
            ) from error
        if not isinstance(result, dict):
            raise LicenseServiceError('The license service returned an invalid response.')
        break
    else:
        raise LicenseServiceError('The license service is still starting. Please try again shortly.')

    if not response.ok:
        raise LicenseServiceError(
            result.get('error') or 'The license service rejected the request.',
            status_code=response.status_code,
        )
    return result


def license_service_health():
    try:
        response = requests.get(api_url('/health'), timeout=(3, 4))
    except requests.RequestException as error:
        raise LicenseServiceError('The license service is starting or unavailable.') from error
    if response.status_code != 200:
        raise LicenseServiceError('The license service is starting or unavailable.')
    try:
        result = response.json()
    except ValueError as error:
        raise LicenseServiceError('The license service returned an invalid health response.') from error
    if not isinstance(result, dict) or result.get('status') != 'ok':
        raise LicenseServiceError('The license service is starting or unavailable.')
    return result


def activate(value, fingerprint=None, expected_edition=None, label=None):
    payload = {
        'license_key': value,
        'device_fingerprint': fingerprint or device_fingerprint(),
        'device_label': label or device_label(),
    }
    if expected_edition in {'cloud', 'local'}:
        payload['expected_edition'] = expected_edition
    return api_request('POST', '/v1/activate', payload)


def authenticate(path, payload):
    token = activation_token()
    is_mobile = is_mobile_client()
    if current_app.config.get('APP_MODE') == 'cloud' and path == '/v1/login' and not is_mobile:
        return api_request('POST', '/v1/cloud-login', payload)
    if token:
        device_path = {
            '/v1/login': '/v1/device-login',
            '/v1/register': '/v1/device-register',
        }.get(path, path)
        return api_request('POST', device_path, {
            **payload,
            'activation_token': token,
            **({'device_fingerprint': device_fingerprint()} if (is_mobile or current_app.config.get('APP_MODE') == 'local') else {}),
        })
    return api_request('POST', path, {
        **payload,
        'license_key': license_key(),
        'device_fingerprint': device_fingerprint(),
    })


def registration_status():
    token = activation_token()
    is_mobile = is_mobile_client()
    if token:
        payload = {'activation_token': token}
        if is_mobile or current_app.config.get('APP_MODE') == 'local':
            payload['device_fingerprint'] = device_fingerprint()
        return api_request('POST', '/v1/registration-status', payload)
    return api_request('POST', '/v1/registration-status', {
        'license_key': license_key(),
        'device_fingerprint': device_fingerprint(),
    })


def google_login_url(return_to, state, cloud_account_login=False):
    base_url = current_app.config.get('LICENSE_API_URL')
    if not base_url:
        raise LicenseServiceError('The license service URL is not configured in this build.')
    values = {'return_to': return_to, 'state': state}
    if current_app.config.get('APP_MODE') == 'cloud' and (
        cloud_account_login or not activation_token()
    ):
        endpoint = '/v1/cloud-google/start'
    elif activation_token():
        values['activation_token'] = activation_token()
        if current_app.config.get('APP_MODE') == 'local':
            values['device_fingerprint'] = device_fingerprint()
        endpoint = '/v1/device-google/start'
    else:
        values['license_key'] = license_key() or ''
        values['device_fingerprint'] = device_fingerprint()
        endpoint = '/v1/google/start'
    return f'{base_url}{endpoint}?{urlencode(values)}'