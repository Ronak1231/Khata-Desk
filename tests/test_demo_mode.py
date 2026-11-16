import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import AccountGroup, Company, Customer, DemoWorkspace, Ledger, User


class DemoModeTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'demo',
            'TESTING': True,
            'SECRET_KEY': 'demo-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
            'DEMO_LOGIN_ID': 'admin',
            'DEMO_LOGIN_PASSWORD': 'Admin@123',
        })
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    @staticmethod
    def _login(client):
        return client.post('/auth/demo', data={
            'username': 'admin',
            'password': 'Admin@123',
        })

    def test_demo_login_uses_displayed_credentials_without_license_service(self):
        login_page = self.client.get('/auth/login')
        with patch(
            'app.services.license_client.api_request',
            side_effect=AssertionError('demo login must not call the license service'),
        ):
            response = self._login(self.client)
            dashboard = self.client.get('/')

        self.assertEqual(login_page.status_code, 200)
        self.assertIn(b'Demo access', login_page.data)
        self.assertIn(b'admin', login_page.data)
        self.assertIn(b'Admin@123', login_page.data)
        self.assertIn(b'Sign in to demo', login_page.data)
        self.assertIn(b'kd-auth-orbit', login_page.data)
        self.assertNotIn(b'24 hours', login_page.data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(dashboard.status_code, 200)

    def test_invalid_demo_credentials_do_not_create_a_workspace(self):
        response = self.client.post('/auth/demo', data={
            'username': 'admin',
            'password': 'wrong-password',
        })

        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertEqual(DemoWorkspace.query.count(), 0)

    def test_each_browser_gets_a_separate_company(self):
        other_client = self.app.test_client()
        self._login(self.client)
        self._login(other_client)

        with self.app.app_context():
            workspaces = DemoWorkspace.query.order_by(DemoWorkspace.license_id).all()
            companies = Company.query.order_by(Company.id).all()

            self.assertEqual(len(workspaces), 2)
            self.assertEqual(len(companies), 2)
            self.assertNotEqual(workspaces[0].license_id, workspaces[1].license_id)
            self.assertNotEqual(companies[0].id, companies[1].id)
            self.assertEqual(
                User.query.filter(User.license_id.in_([w.license_id for w in workspaces])).count(),
                2,
            )

    def test_expired_demo_workspace_and_company_data_are_removed(self):
        self._login(self.client)
        with self.client.session_transaction() as browser_session:
            license_id = browser_session['demo_workspace_id']

        with self.app.app_context():
            company_id = Company.query.filter_by(license_id=license_id).one().id
            db.session.add(Customer(
                company_id=company_id,
                ledger_id=1,
                name='Temporary demo customer',
            ))
            workspace = db.session.get(DemoWorkspace, license_id)
            workspace.expires_at = datetime.utcnow() - timedelta(seconds=1)
            db.session.commit()

        response = self.client.get('/auth/login')

        with self.app.app_context():
            self.assertEqual(response.status_code, 200)
            self.assertEqual(DemoWorkspace.query.filter_by(license_id=license_id).count(), 0)
            self.assertEqual(User.query.filter_by(license_id=license_id).count(), 0)
            self.assertEqual(Company.query.filter_by(license_id=license_id).count(), 0)
            self.assertEqual(Customer.query.filter_by(company_id=company_id).count(), 0)
            self.assertEqual(AccountGroup.query.filter_by(company_id=company_id).count(), 0)
            self.assertEqual(Ledger.query.filter_by(company_id=company_id).count(), 0)


if __name__ == '__main__':
    unittest.main()
