import hashlib
import http.client
import unittest
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer
import threading
from flask import Flask
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlparse

from app.routes.auth import auth_bp
from license_manager import OAuthCallbackHandler
from license_api import Account, Device, License, LoginTicket, OwnerLoginTicket, create_app, db


class LicenseApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'AUTO_CREATE_TABLES': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SECRET_KEY': 'test-secret',
            'SESSION_COOKIE_SECURE': False,
            'OWNER_EMAIL': 'creator@example.com',
            'WTF_CSRF_ENABLED': False,
            'RATELIMIT_ENABLED': False,
        })
        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()
        self.license_key = 'VB-test-license'
        self.fingerprint = 'a' * 64
        self.license = License(
            key_hash=hashlib.sha256(self.license_key.encode()).hexdigest(),
            name='Test Company',
            edition='local',
            max_users=2,
            max_devices=1,
            is_active=True,
        )
        db.session.add(self.license)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def activate(self, fingerprint=None):
        return self.client.post('/v1/activate', json={
            'license_key': self.license_key,
            'device_fingerprint': fingerprint or self.fingerprint,
            'expected_edition': self.license.edition,
        })

    def register(self, email, fingerprint=None):
        return self.client.post('/v1/register', json={
            'license_key': self.license_key,
            'device_fingerprint': fingerprint or self.fingerprint,
            'email': email,
            'full_name': email.split('@')[0],
            'password': 'safe-passphrase-123',
        })

    def test_device_and_user_caps_are_enforced(self):
        self.assertEqual(self.activate().status_code, 200)
        self.assertEqual(self.activate('b' * 64).status_code, 409)
        first = self.register('admin@gmail.com')
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.register('staff@gmail.com').status_code, 403)
        headers = {'Authorization': f"Bearer {first.json['access_token']}"}
        headers['X-Device-Fingerprint'] = self.fingerprint
        second = self.client.post('/v1/users', headers=headers, json={
            'username': 'staff',
            'email': 'staff@gmail.com',
            'full_name': 'Staff',
            'password': 'safe-passphrase-456',
        })
        third = self.client.post('/v1/users', headers=headers, json={
            'username': 'extra',
            'email': 'extra@gmail.com',
            'full_name': 'Extra',
            'password': 'safe-passphrase-789',
        })
        self.assertEqual(second.status_code, 201)
        self.assertEqual(third.status_code, 409)
        self.assertTrue(first.json['user']['is_admin'])
        self.assertFalse(second.json['user']['is_admin'])
        self.assertEqual(second.json['user']['username'], 'staff')

    def test_local_key_is_rejected_for_cloud_activation_without_registering_device(self):
        response = self.client.post('/v1/activate', json={
            'license_key': self.license_key,
            'device_fingerprint': self.fingerprint,
            'expected_edition': 'cloud',
        })

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json['error'],
            'This is a Local license key. Enter a valid Cloud access key.',
        )
        self.assertEqual(Device.query.filter_by(license_id=self.license.id).count(), 0)

    def test_activation_token_avoids_reactivation_and_closes_public_signup(self):
        activation = self.activate()
        token = activation.json['activation_token']
        status = self.client.post('/v1/registration-status', json={
            'activation_token': token,
            'device_fingerprint': self.fingerprint,
        })
        self.assertTrue(status.json['registration_open'])

        first = self.client.post('/v1/device-register', json={
            'activation_token': token,
            'device_fingerprint': self.fingerprint,
            'username': 'owner',
            'email': 'owner@example.com',
            'full_name': 'License Admin',
            'password': 'safe-passphrase-123',
        })
        self.assertEqual(first.status_code, 201)
        login = self.client.post('/v1/device-login', json={
            'activation_token': token,
            'device_fingerprint': self.fingerprint,
            'email': 'owner@example.com',
            'password': 'safe-passphrase-123',
        })
        self.assertEqual(login.status_code, 200)
        self.assertEqual(
            self.client.post('/v1/registration-status', json={
                'activation_token': token,
                'device_fingerprint': self.fingerprint,
            }).json['registration_open'],
            False,
        )
        self.assertEqual(self.client.post('/v1/device-register', json={
            'activation_token': token,
            'device_fingerprint': self.fingerprint,
            'username': 'late',
            'email': 'late@example.com',
            'full_name': 'Uninvited',
            'password': 'safe-passphrase-456',
        }).status_code, 403)

    def test_activation_can_replace_a_different_locally_saved_license(self):
        app = Flask(__name__)
        app.config.update(SECRET_KEY='test-secret', TESTING=True)
        app.register_blueprint(auth_bp)
        activation_result = {'license_id': 2}
        with patch('app.routes.auth.activate', return_value=activation_result) as activate, \
                patch('app.routes.auth.license_key', return_value='old-license'), \
                patch('app.routes.auth.save_license_key') as save_license_key:
            response = app.test_client().post('/auth/activate', data={'license_key': 'new-license'})

        self.assertEqual(response.status_code, 302)
        activate.assert_called_once_with('new-license')
        save_license_key.assert_called_once_with('new-license', activation_result)

    def test_company_admin_can_create_another_admin_within_the_user_limit(self):
        self.activate()
        admin = self.register('admin@gmail.com').json
        headers = {'Authorization': f"Bearer {admin['access_token']}"}
        headers['X-Device-Fingerprint'] = self.fingerprint
        response = self.client.post('/v1/users', headers=headers, json={
            'email': 'ronak@gmail.com',
            'full_name': 'Ronak',
            'password': 'safe-passphrase-456',
            'role': 'admin',
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json['user']['is_admin'])
        ronak = Account.query.filter_by(email='ronak@gmail.com').one()
        self.assertEqual(ronak.role, 'admin')

    def test_platform_admin_can_assign_roles_reset_passwords_and_delete_users(self):
        self.activate()
        ticket_code = 'platform-admin-account-ticket'
        db.session.add(OwnerLoginTicket(
            code_hash=hashlib.sha256(ticket_code.encode()).hexdigest(),
            owner_email='creator@example.com',
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        ))
        db.session.commit()
        owner_token = self.client.post('/v1/owner/token', json={'ticket': ticket_code}).json['access_token']
        owner_headers = {'Authorization': f'Bearer {owner_token}'}

        admin_response = self.client.post(
            f'/v1/owner/licenses/{self.license.id}/users',
            headers=owner_headers,
            json={
                'username': 'company-admin',
                'email': 'company-admin@example.com',
                'full_name': 'Company Admin',
                'password': 'safe-passphrase-123',
                'role': 'admin',
            },
        )
        user_response = self.client.post(
            f'/v1/owner/licenses/{self.license.id}/users',
            headers=owner_headers,
            json={
                'username': 'staff',
                'email': 'staff@example.com',
                'full_name': 'Staff Member',
                'password': 'safe-passphrase-456',
                'role': 'user',
            },
        )
        self.assertEqual(admin_response.status_code, 201)
        self.assertEqual(admin_response.json['user']['role'], 'admin')
        self.assertEqual(user_response.status_code, 201)
        staff_id = user_response.json['user']['id']

        login = self.client.post('/v1/login', json={
            'license_key': self.license_key,
            'device_fingerprint': self.fingerprint,
            'email': 'staff@example.com',
            'password': 'safe-passphrase-456',
        })
        staff_headers = {'Authorization': f"Bearer {login.json['access_token']}"}
        staff_headers['X-Device-Fingerprint'] = self.fingerprint
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.client.get('/v1/session', headers=staff_headers).status_code, 200)

        changed = self.client.patch(
            f'/v1/owner/licenses/{self.license.id}/users/{staff_id}',
            headers=owner_headers,
            json={'password': 'safe-passphrase-789'},
        )
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(self.client.get('/v1/session', headers=staff_headers).status_code, 401)
        self.assertEqual(self.client.post('/v1/login', json={
            'license_key': self.license_key,
            'device_fingerprint': self.fingerprint,
            'email': 'staff@example.com',
            'password': 'safe-passphrase-789',
        }).status_code, 200)
        self.assertEqual(self.client.delete(
            f"/v1/owner/licenses/{self.license.id}/users/{admin_response.json['user']['id']}",
            headers=owner_headers,
        ).status_code, 409)
        self.assertEqual(self.client.delete(
            f'/v1/owner/licenses/{self.license.id}/users/{staff_id}',
            headers=owner_headers,
        ).status_code, 200)

    def test_device_activation_does_not_bypass_license_scope(self):
        self.activate()
        first_admin = self.register('admin@gmail.com').json
        second_license_key = 'VB-another-license'
        second_license = License(
            key_hash=hashlib.sha256(second_license_key.encode()).hexdigest(),
            name='Other Company',
            max_users=2,
            max_devices=1,
            is_active=True,
        )
        db.session.add(second_license)
        db.session.commit()
        other_device = 'c' * 64
        other_activation = self.client.post('/v1/activate', json={
            'license_key': second_license_key,
            'device_fingerprint': other_device,
        })
        status = self.client.post('/v1/registration-status', json={
            'activation_token': other_activation.json['activation_token'],
            'device_fingerprint': other_device,
        })
        self.assertEqual(status.status_code, 200)
        self.assertTrue(status.json['registration_open'])
        other_admin = self.client.post('/v1/register', json={
            'license_key': second_license_key,
            'device_fingerprint': other_device,
            'email': 'other@gmail.com',
            'full_name': 'Other Admin',
            'password': 'safe-passphrase-789',
        })
        self.assertEqual(other_admin.status_code, 201)
        self.assertTrue(other_admin.json['user']['is_admin'])
        self.assertEqual(other_admin.json['user']['license_id'], second_license.id)
        other_admin = other_admin.json
        headers = {'Authorization': f"Bearer {other_admin['access_token']}"}
        ronak = self.client.post('/v1/users', headers={
            'Authorization': f"Bearer {first_admin['access_token']}",
            'X-Device-Fingerprint': self.fingerprint}, json={
                'email': 'ronak@gmail.com',
                'full_name': 'Ronak',
                'password': 'safe-passphrase-456',
            }).json['user']
        response = self.client.patch(f"/v1/users/{ronak['id']}", headers=headers, json={'is_active': False})
        self.assertEqual(response.status_code, 404)

    def test_same_email_can_be_registered_for_different_licenses(self):
        self.assertEqual(self.activate().status_code, 200)
        first = self.register('shared@example.com')
        self.assertEqual(first.status_code, 201)

        second_license_key = 'VB-shared-email-license'
        second_license = License(
            key_hash=hashlib.sha256(second_license_key.encode()).hexdigest(),
            name='Second Company',
            edition='local',
            max_users=2,
            max_devices=1,
            is_active=True,
        )
        db.session.add(second_license)
        db.session.commit()
        second_fingerprint = 'b' * 64
        self.assertEqual(self.client.post('/v1/activate', json={
            'license_key': second_license_key,
            'device_fingerprint': second_fingerprint,
            'expected_edition': 'local',
        }).status_code, 200)
        second = self.client.post('/v1/register', json={
            'license_key': second_license_key,
            'device_fingerprint': second_fingerprint,
            'email': 'shared@example.com',
            'full_name': 'Shared User',
            'password': 'safe-passphrase-456',
        })
        self.assertEqual(second.status_code, 201)
        self.assertNotEqual(first.json['user']['license_id'], second.json['user']['license_id'])

    def test_owner_license_delete_removes_license_records(self):
        self.activate()
        account = self.register('remove@example.com')
        login_ticket = LoginTicket(
            code_hash=hashlib.sha256(b'login-ticket').hexdigest(),
            license_id=self.license.id,
            device_fingerprint=self.fingerprint,
            account_id=account.json['user']['id'],
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        )
        db.session.add(login_ticket)
        owner_ticket = 'owner-delete-ticket'
        db.session.add(OwnerLoginTicket(
            code_hash=hashlib.sha256(owner_ticket.encode()).hexdigest(),
            owner_email='creator@example.com',
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        ))
        db.session.commit()
        owner_token = self.client.post(
            '/v1/owner/token',
            json={'ticket': owner_ticket},
        ).json['access_token']
        response = self.client.delete(
            f'/v1/owner/licenses/{self.license.id}',
            headers={'Authorization': f'Bearer {owner_token}'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(db.session.get(License, self.license.id))
        self.assertEqual(Account.query.filter_by(license_id=self.license.id).count(), 0)
        self.assertEqual(Device.query.filter_by(license_id=self.license.id).count(), 0)
        self.assertEqual(LoginTicket.query.filter_by(license_id=self.license.id).count(), 0)

    def test_owner_desktop_ticket_is_one_time_and_controls_license_api(self):
        ticket_code = 'one-time-owner-ticket'
        db.session.add(OwnerLoginTicket(
            code_hash=hashlib.sha256(ticket_code.encode()).hexdigest(),
            owner_email='creator@example.com',
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        ))
        db.session.commit()

        login = self.client.post('/v1/owner/token', json={'ticket': ticket_code})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.client.post('/v1/owner/token', json={'ticket': ticket_code}).status_code, 401)
        owner_headers = {'Authorization': f"Bearer {login.json['access_token']}"}

        created = self.client.post('/v1/owner/licenses', headers=owner_headers, json={
            'name': 'Desktop-managed license',
            'edition': 'local',
            'max_users': 4,
            'max_devices': 2,
        })
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.json['license_key'].startswith('KD-'))
        self.assertNotEqual(
            hashlib.sha256(created.json['license_key'].encode()).hexdigest(),
            created.json['license_key'],
        )
        licenses = self.client.get('/v1/owner/licenses', headers=owner_headers)
        self.assertEqual(licenses.status_code, 200)
        self.assertTrue(any(item['name'] == 'Desktop-managed license' for item in licenses.json['licenses']))
        self.assertEqual(self.client.get('/v1/owner/licenses').status_code, 401)
        self.assertEqual(self.client.get('/owner/login').status_code, 410)

    def test_cloud_editions_have_user_caps_without_pc_caps(self):
        cloud_key = 'VB-cloud-test-license'
        cloud_license = License(
            key_hash=hashlib.sha256(cloud_key.encode()).hexdigest(),
            name='Cloud Company',
            edition='cloud',
            max_users=2,
            max_devices=1,
            is_active=True,
        )
        db.session.add(cloud_license)
        db.session.commit()
        first_device = {'license_key': cloud_key, 'device_fingerprint': 'c' * 64}
        self.assertEqual(self.client.post('/v1/activate', json=first_device).status_code, 200)
        second_device = {'license_key': cloud_key, 'device_fingerprint': 'd' * 64}
        self.assertEqual(self.client.post('/v1/activate', json=second_device).status_code, 200)

        first_admin = self.client.post('/v1/register', json={
            **second_device,
            'username': 'cloud-admin',
            'email': 'cloud-admin@example.com',
            'full_name': 'Cloud Admin',
            'password': 'safe-passphrase-123',
        })
        self.assertEqual(first_admin.status_code, 201)
        admin_headers = {'Authorization': 'Bearer ' + first_admin.json['access_token']}
        added_user = self.client.post('/v1/users', headers=admin_headers, json={
            'username': 'cloud-user',
            'email': 'cloud-user@example.com',
            'full_name': 'Cloud User',
            'password': 'safe-passphrase-456',
        })
        self.assertEqual(added_user.status_code, 201)
        over_limit = self.client.post('/v1/users', headers=admin_headers, json={
            'username': 'over-limit',
            'email': 'over-limit@example.com',
            'full_name': 'Over Limit',
            'password': 'safe-passphrase-789',
        })
        self.assertEqual(over_limit.status_code, 409)

        cloud_login = self.client.post('/v1/cloud-login', json={
            'email': 'cloud-user@example.com',
            'password': 'safe-passphrase-456',
        })
        self.assertEqual(cloud_login.status_code, 200)
        cloud_headers = {'Authorization': 'Bearer ' + cloud_login.json['access_token']}
        self.assertEqual(self.client.get('/v1/session', headers=cloud_headers).status_code, 200)

    def test_owner_selects_license_edition_and_can_recover_or_replace_keys(self):
        ticket_code = 'owner-create-license-ticket'
        db.session.add(OwnerLoginTicket(
            code_hash=hashlib.sha256(ticket_code.encode()).hexdigest(),
            owner_email='creator@example.com',
            expires_at=datetime.utcnow() + timedelta(minutes=2),
        ))
        db.session.commit()
        owner_token = self.client.post('/v1/owner/token', json={'ticket': ticket_code}).json['access_token']
        headers = {'Authorization': f'Bearer {owner_token}'}

        cloud = self.client.post('/v1/owner/licenses', headers=headers, json={
            'name': 'Cloud customer',
            'edition': 'cloud',
            'max_users': 10,
        })
        self.assertEqual(cloud.status_code, 201)
        cloud_license = cloud.json['license']
        self.assertEqual(cloud_license['edition'], 'cloud')
        self.assertIsNone(cloud_license['max_devices'])
        recovered = self.client.get(f"/v1/owner/licenses/{cloud_license['id']}/key", headers=headers)
        self.assertEqual(recovered.json['license_key'], cloud.json['license_key'])

        unrecoverable = self.client.get(f"/v1/owner/licenses/{self.license.id}/key", headers=headers)
        self.assertEqual(unrecoverable.status_code, 409)
        rotated = self.client.post(
            f"/v1/owner/licenses/{self.license.id}/key/rotate",
            headers=headers,
        )
        self.assertEqual(rotated.status_code, 200)
        recovered_rotated = self.client.get(f"/v1/owner/licenses/{self.license.id}/key", headers=headers)
        self.assertEqual(recovered_rotated.json['license_key'], rotated.json['license_key'])

        local = self.client.post('/v1/owner/licenses', headers=headers, json={
            'name': 'Local customer',
            'edition': 'local',
            'max_users': 4,
            'max_devices': 3,
        })
        self.assertEqual(local.status_code, 201)
        self.assertEqual(local.json['license']['edition'], 'local')
        self.assertEqual(local.json['license']['max_devices'], 3)

    def test_google_owner_callback_returns_one_time_ticket_to_local_app(self):
        with self.client.session_transaction() as browser_session:
            browser_session['owner_desktop_login'] = {'port': 49321, 'state': 'local-state-value-1234567890123456'}
        google = Mock()
        google.authorize_access_token.return_value = {'userinfo': {
            'email': 'creator@example.com',
            'email_verified': True,
            'name': 'Product Creator',
        }}
        with patch('license_api.oauth.create_client', return_value=google):
            response = self.client.get('/owner/callback')

        self.assertEqual(response.status_code, 302)
        callback = urlparse(response.location)
        self.assertEqual(callback.netloc, '127.0.0.1:49321')
        self.assertEqual(callback.path, '/oauth/callback')
        callback_query = parse_qs(callback.query)
        self.assertEqual(callback_query['state'][0], 'local-state-value-1234567890123456')
        exchange = self.client.post('/v1/owner/token', json={'ticket': callback_query['ticket'][0]})
        self.assertEqual(exchange.status_code, 200)

    def test_manager_ignores_non_callback_requests_during_google_login(self):
        callback_server = ThreadingHTTPServer(('127.0.0.1', 0), OAuthCallbackHandler)
        callback_server.expected_state = 'expected-state-value-1234567890123456'
        callback_server.auth_complete = threading.Event()
        callback_server.auth_ticket = None
        callback_server.auth_error = None
        thread = threading.Thread(target=callback_server.serve_forever, daemon=True)
        thread.start()
        try:
            connection = http.client.HTTPConnection('127.0.0.1', callback_server.server_port, timeout=3)
            connection.request('GET', '/favicon.ico')
            response = connection.getresponse()
            self.assertEqual(response.status, 404)
            response.read()
            self.assertFalse(callback_server.auth_complete.is_set())
            self.assertIsNone(callback_server.auth_error)

            connection.request(
                'GET',
                '/oauth/callback?state=expected-state-value-1234567890123456&ticket=one-time-ticket',
            )
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            response.read()
            self.assertTrue(callback_server.auth_complete.is_set())
            self.assertEqual(callback_server.auth_ticket, 'one-time-ticket')
            connection.close()
        finally:
            callback_server.shutdown()
            callback_server.server_close()
            thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()