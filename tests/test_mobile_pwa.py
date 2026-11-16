import unittest
from unittest.mock import Mock, patch

from app import create_app
from app.services.license_client import LicenseServiceError, api_request


class MobilePWATestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('development', {
            'TESTING': True,
            'SECRET_KEY': 'test-mobile-key',
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'WTF_CSRF_ENABLED': False
        })
        self.client = self.app.test_client()

    def test_manifest_json(self):
        response = self.client.get('/manifest.json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/manifest+json', response.content_type)
        data = response.get_json()
        self.assertEqual(data.get('short_name'), 'Khata Desk')
        self.assertEqual(data.get('display'), 'standalone')

    def test_service_worker_js(self):
        response = self.client.get('/sw.js')
        self.assertEqual(response.status_code, 200)
        self.assertIn('javascript', response.content_type)
        self.assertEqual(response.headers.get('Service-Worker-Allowed'), '/')
        self.assertIn(b'khata-desk-cache', response.data)

    def test_android_activation_preserves_case_sensitive_license_key(self):
        license_key = 'KD-aBcdEfGhIjKlMnOpQrStUvWxYz_1234567890'
        with patch('app.routes.android_api.license_activate', return_value={
            'edition': 'cloud',
            'license_name': 'Test Cloud License',
        }) as activate:
            response = self.client.post('/api/android/activate', json={
                'license_key': license_key,
                'fingerprint': 'a' * 64,
                'label': 'Android Phone',
            })

        self.assertEqual(response.status_code, 200)
        activate.assert_called_once_with(
            value=license_key,
            fingerprint='a' * 64,
            label='Android Phone',
        )

    def test_android_license_check_preserves_case_sensitive_key(self):
        license_key = 'KD-aBcdEfGhIjKlMnOpQrStUvWxYz_1234567890'
        with patch('app.routes.android_api.license_activate') as activate:
            response = self.client.post('/api/android/check', json={
                'license_key': license_key,
                'fingerprint': 'b' * 64,
            })

        self.assertEqual(response.status_code, 200)
        activate.assert_called_once_with(
            value=license_key,
            fingerprint='b' * 64,
            label='Android Phone',
        )

    def test_license_api_health_reports_ready_service(self):
        with patch('app.services.license_client.license_service_health', return_value={'status': 'ok'}):
            response = self.client.get('/health/license-api')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {'status': 'ok'})

    def test_license_api_health_reports_service_still_starting(self):
        with patch('app.services.license_client.license_service_health', side_effect=LicenseServiceError('unavailable')):
            response = self.client.get('/health/license-api')

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {'status': 'starting'})

    def test_retryable_license_request_retries_service_unavailable_response(self):
        waking = Mock(status_code=503, ok=False)
        waking.json.return_value = {'error': 'starting'}
        ready = Mock(status_code=200, ok=True)
        ready.json.return_value = {'access_token': 'test-token'}
        with self.app.test_request_context('/auth/login'), \
                patch('app.services.license_client.requests.request', side_effect=[waking, ready]) as request, \
                patch('app.services.license_client.time.sleep'):
            result = api_request('POST', '/v1/cloud-login', {'email': 'user@example.com'})

        self.assertEqual(result, {'access_token': 'test-token'})
        self.assertEqual(request.call_count, 2)

    def test_account_registration_is_not_retried(self):
        unavailable = Mock(status_code=503, ok=False)
        unavailable.json.return_value = {'error': 'starting'}
        with self.app.test_request_context('/auth/register'), \
                patch('app.services.license_client.requests.request', return_value=unavailable) as request, \
                patch('app.services.license_client.time.sleep') as sleep:
            with self.assertRaises(LicenseServiceError):
                api_request('POST', '/v1/device-register', {'email': 'user@example.com'})

        request.assert_called_once()
        sleep.assert_not_called()


if __name__ == '__main__':
    unittest.main()
