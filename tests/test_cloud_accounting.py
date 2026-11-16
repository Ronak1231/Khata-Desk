import unittest
from datetime import date
from html.parser import HTMLParser
from io import BytesIO
from PIL import Image
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import AccountGroup, Company, CustomField, CustomFieldValue, Ledger, User, Voucher, VoucherLine
from app.services.accounting_service import AccountingService
from app.services.seed_service import ensure_license_company
from app.services.license_client import LicenseServiceError


class DashboardMetricParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.metric_links = 0
        self.metric_icons = 0
        self.in_metric_link = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'a' and 'dashboard-metric' in attributes.get('class', '').split():
            self.metric_links += 1
            self.in_metric_link = True
        elif tag == 'i' and self.in_metric_link:
            self.metric_icons += 1

    def handle_endtag(self, tag):
        if tag == 'a' and self.in_metric_link:
            self.in_metric_link = False


class CloudAccountingTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('production', {
            'APP_ENV': 'production',
            'TESTING': True,
            'SECRET_KEY': 'cloud-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()
        self.company_one = ensure_license_company(101, 'Company One')
        self.company_two = ensure_license_company(202, 'Company Two')
        self.admin = self._user('admin@example.com', 101, is_admin=True)
        self.staff = self._user('staff@example.com', 101)
        self.other_company_user = self._user('other@example.com', 202)
        db.session.add_all([
            self._voucher(self.company_one, self.staff, 'STAFF-1'),
            self._voucher(self.company_one, self.admin, 'ADMIN-1'),
            self._voucher(self.company_two, self.other_company_user, 'OTHER-COMPANY-1'),
        ])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    @staticmethod
    def _user(email, license_id, is_admin=False):
        user = User(
            username=email.split('@')[0],
            email=email,
            license_id=license_id,
            full_name=email.split('@')[0],
            is_admin=is_admin,
            is_active=True,
        )
        db.session.add(user)
        db.session.flush()
        return user

    @staticmethod
    def _voucher(company, user, number):
        return Voucher(
            company_id=company.id,
            voucher_type='Sales',
            voucher_number=number,
            date=date.today(),
            created_by_id=user.id,
        )

    def _login_as(self, user):
        with self.client.session_transaction() as browser_session:
            browser_session['_user_id'] = str(user.id)
            browser_session['_fresh'] = True
            browser_session['license_access_token'] = 'test-access-token'
            browser_session['license_id'] = user.license_id

    def test_company_admin_and_standard_user_are_scoped_to_company_work(self):
        self._login_as(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            response = self.client.get('/vouchers/')
            reports_response = self.client.get('/reports/trial-balance')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'STAFF-1', response.data)
        self.assertNotIn(b'ADMIN-1', response.data)
        self.assertNotIn(b'OTHER-COMPANY-1', response.data)
        self.assertEqual(reports_response.status_code, 403)

        self._login_as(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            admin_response = self.client.get('/vouchers/')

        self.assertEqual(admin_response.status_code, 200)
        self.assertIn(b'STAFF-1', admin_response.data)
        self.assertIn(b'ADMIN-1', admin_response.data)
        self.assertNotIn(b'OTHER-COMPANY-1', admin_response.data)
        self.assertIn(b'Created By', admin_response.data)

    def test_dashboard_and_voucher_register_respect_selected_date_range(self):
        self._login_as(self.admin)
        active_year = next(year for year in self.company_one.financial_years if year.is_active)
        today = date.today()
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            dashboard = self.client.get(
                f'/?financial_year={active_year.id}&from_date={today.isoformat()}&to_date={today.isoformat()}'
            )
            vouchers = self.client.get(
                f'/vouchers/?financial_year={active_year.id}&from_date={active_year.start_date.isoformat()}&to_date={active_year.start_date.isoformat()}'
            )

        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b'Sales trend', dashboard.data)
        self.assertIn(today.isoformat().encode(), dashboard.data)
        metric_parser = DashboardMetricParser()
        metric_parser.feed(dashboard.get_data(as_text=True))
        self.assertEqual(metric_parser.metric_links, 4)
        self.assertEqual(metric_parser.metric_icons, 4)
        self.assertEqual(vouchers.status_code, 200)
        self.assertNotIn(b'ADMIN-1', vouchers.data)

    def test_report_routes_apply_financial_year_and_date_filters(self):
        self._login_as(self.admin)
        active_year = next(year for year in self.company_one.financial_years if year.is_active)
        query = f'?financial_year={active_year.id}&from_date={active_year.start_date.isoformat()}&to_date={active_year.end_date.isoformat()}'
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            responses = [
                self.client.get('/reports/trial-balance' + query),
                self.client.get('/reports/profit-and-loss' + query),
                self.client.get('/reports/day-book' + query),
                self.client.get('/reports/stock-summary' + query),
            ]
            invalid_range = self.client.get(
                f'/reports/profit-and-loss?financial_year={active_year.id}&from_date=2027-04-01&to_date=2027-04-30'
            )
            invalid_year = self.client.get('/reports/day-book?financial_year=999999')

        self.assertTrue(all(response.status_code == 200 for response in responses))
        self.assertEqual(invalid_range.status_code, 400)
        self.assertEqual(invalid_year.status_code, 400)

    def test_standard_user_dashboard_hides_admin_only_summaries(self):
        self._login_as(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'STOCK IN HAND VALUE', response.data)
        self.assertNotIn(b'P&amp;L Summary', response.data)
        self.assertNotIn(b'Total Expenses:', response.data)
        self.assertNotIn(b'Net Profit / Margin:', response.data)

    def test_each_license_gets_a_distinct_empty_company_chart(self):
        self.assertNotEqual(self.company_one.id, self.company_two.id)
        self.assertEqual(
            Company.query.filter_by(license_id=101).one().name,
            'Company One',
        )
        self.assertEqual(
            Company.query.filter_by(license_id=202).one().name,
            'Company Two',
        )
        self.assertEqual(self.company_one.license_id, 101)
        self.assertEqual(self.company_two.license_id, 202)

    def test_invoice_pdf_is_generated_without_persisting_a_local_file(self):
        voucher = Voucher.query.filter_by(voucher_number='ADMIN-1').one()
        self.company_one.settings.invoice_layout = json.dumps({
            'order': ['heading', 'company', 'customer', 'items', 'tax', 'custom_fields', 'footer'],
            'title': 'CUSTOM TAX INVOICE',
            'footer_text': 'Thank you for your business',
            'margin_top': 12,
            'margin_right': 14,
            'margin_bottom': 20,
            'margin_left': 14,
            'accent': '#24845b',
            'title_alignment': 'left',
        })
        logo_buffer = BytesIO()
        Image.new('RGB', (80, 24), 'blue').save(logo_buffer, format='PNG')
        signature_buffer = BytesIO()
        Image.new('RGBA', (120, 30), 'black').save(signature_buffer, format='PNG')
        self.company_one.settings.logo_data = logo_buffer.getvalue()
        self.company_one.settings.logo_mimetype = 'image/png'
        self.company_one.settings.signature_data = signature_buffer.getvalue()
        self.company_one.settings.signature_mimetype = 'image/png'
        custom_field = CustomField(
            company_id=self.company_one.id,
            entity_type='voucher',
            key='purchase_order',
            label='Purchase order',
            field_type='text',
            include_in_pdf=True,
        )
        db.session.add(custom_field)
        db.session.flush()
        db.session.add(CustomFieldValue(
            company_id=self.company_one.id,
            field_id=custom_field.id,
            entity_type='voucher',
            record_id=voucher.id,
            value='PO-2026-001',
        ))
        db.session.commit()
        self._login_as(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            detail_response = self.client.get(f'/vouchers/{voucher.id}')
            response = self.client.get(f'/vouchers/{voucher.id}/pdf')

        self.assertEqual(detail_response.status_code, 200)
        self.assertIn(b'Purchase order', detail_response.data)
        self.assertIn(b'PO-2026-001', detail_response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/pdf')
        self.assertTrue(response.data.startswith(b'%PDF'))

    def test_profit_and_loss_uses_only_the_requested_posted_date_range(self):
        income_group = AccountGroup(
            company_id=self.company_one.id,
            name='Test Income',
            nature='Income',
        )
        expense_group = AccountGroup(
            company_id=self.company_one.id,
            name='Test Expense',
            nature='Expense',
        )
        db.session.add_all([income_group, expense_group])
        db.session.flush()
        income = Ledger(
            company_id=self.company_one.id,
            group_id=income_group.id,
            name='Test Sales',
        )
        expense = Ledger(
            company_id=self.company_one.id,
            group_id=expense_group.id,
            name='Test Expense Ledger',
        )
        db.session.add_all([income, expense])
        db.session.flush()

        entries = [
            (date(2025, 3, 31), income, '0', '2000'),
            (date(2026, 4, 15), income, '0', '1000'),
            (date(2025, 3, 31), expense, '500', '0'),
            (date(2026, 4, 16), expense, '1300', '0'),
        ]
        for index, (entry_date, ledger, debit, credit) in enumerate(entries):
            voucher = Voucher(
                company_id=self.company_one.id,
                voucher_type='Journal',
                voucher_number=f'PNL-{index}',
                date=entry_date,
                created_by_id=self.admin.id,
                status='Posted',
            )
            db.session.add(voucher)
            db.session.flush()
            db.session.add(VoucherLine(
                voucher_id=voucher.id,
                ledger_id=ledger.id,
                debit=debit,
                credit=credit,
            ))
        db.session.commit()

        pnl = AccountingService.get_profit_and_loss(
            self.company_one.id,
            from_date=date(2026, 4, 1),
            to_date=date(2027, 3, 31),
        )

        self.assertEqual(pnl['total_income'], 1000)
        self.assertEqual(pnl['total_expense'], 1300)
        self.assertEqual(pnl['net_profit'], -300)

    def test_report_pages_use_focused_print_styles_and_day_book_has_print_action(self):
        self._login_as(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            pnl = self.client.get('/reports/profit-and-loss')
            trial_balance = self.client.get('/reports/trial-balance')
            stock = self.client.get('/reports/stock-summary')
            day_book = self.client.get('/reports/day-book')

        for response in (pnl, trial_balance, stock, day_book):
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'@media print', response.data)
        # shared print rules (hide sidebar/top bar, flatten cards) live in the design-system stylesheet
        stylesheet = self.client.get('/static/css/khata.css')
        self.assertEqual(stylesheet.status_code, 200)
        self.assertIn(b'@media print', stylesheet.data)
        self.assertIn(b'.kd-sidebar', stylesheet.data)
        stylesheet.close()
        self.assertIn(b'window.print()', day_book.data)
        self.assertIn(self.company_one.name.encode(), day_book.data)


class ActivationSessionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('production', {
            'APP_ENV': 'production',
            'TESTING': True,
            'SECRET_KEY': 'activation-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        self.client = self.app.test_client()

    def test_opening_login_does_not_reactivate_an_existing_device(self):
        with self.client.session_transaction() as browser_session:
            browser_session['activation_token'] = 'already-activated'
            browser_session['license_id'] = 44
            browser_session['device_fingerprint'] = 'a' * 64
        with patch('app.routes.auth.registration_status', return_value={'registration_open': False}), \
                patch('app.routes.auth.activate') as activate:
            response = self.client.get('/auth/login')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'Activate Khata Desk', response.data)
        activate.assert_not_called()

    def test_cloud_login_page_does_not_request_a_device_activation(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'cloud-login-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        with patch('app.routes.auth.registration_status') as status:
            response = app.test_client().get('/auth/login')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'Activate Khata Desk', response.data)
        self.assertIn(b'Register / activate a license', response.data)
        self.assertIn(b'href="/auth/activate"', response.data)
        self.assertIn(b'Ask the administrator to create your account', response.data)
        status.assert_not_called()

    def test_cloud_login_ignores_stale_device_activation(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'stale-cloud-activation-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        client = app.test_client()
        with client.session_transaction() as browser_session:
            browser_session['activation_token'] = 'expired-device-token'
            browser_session['license_id'] = 46

        with patch('app.routes.auth.registration_status') as status:
            response = client.get('/auth/login')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/auth/activate"', response.data)
        status.assert_not_called()

    def test_stale_cloud_activation_on_registration_returns_to_license_entry(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'stale-cloud-registration-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        client = app.test_client()
        with client.session_transaction() as browser_session:
            browser_session['activation_token'] = 'expired-device-token'
            browser_session['legacy_license_key'] = 'old-license-key'
        with patch('app.routes.auth.registration_status', side_effect=LicenseServiceError(
            'Activate this PC with a valid license before registering.',
            status_code=403,
        )):
            response = client.get('/auth/register')

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers['Location'].endswith('/auth/activate'))
        self.assertIn('khata_activation_token=;', response.headers.get('Set-Cookie', ''))
        with client.session_transaction() as browser_session:
            self.assertNotIn('activation_token', browser_session)
            self.assertNotIn('legacy_license_key', browser_session)

    def test_cloud_license_setup_page_explains_first_admin_registration(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'cloud-license-setup-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })

        response = app.test_client().get('/auth/activate')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Register Khata Desk Cloud', response.data)
        self.assertIn(b'set up the license administrator', response.data)
        self.assertNotIn(b'Activate this PC', response.data)

    def test_cloud_activation_displays_specific_error_for_local_license_key(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'cloud-activation-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        self.assertEqual(app.config['APP_MODE'], 'cloud')
        with patch('app.routes.auth.activate', return_value={
            'license_id': 46,
            'edition': 'local',
            'activation_token': 'local-activation-token',
        }) as activate:
            response = app.test_client().post('/auth/activate', data={
                'license_key': 'local-license-key',
                'device_fingerprint': 'c' * 64,
            }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This is not a Cloud access key. Enter a valid Cloud access key.', response.data)
        activate.assert_called_once_with(
            'local-license-key',
            'c' * 64,
            expected_edition='cloud',
            label=None,
        )

    def test_production_app_defaults_invalid_edition_mode_to_cloud(self):
        with patch.dict('os.environ', {
            'SECRET_KEY': 'cloud-production-mode-test-secret',
            'DATABASE_URL': 'postgresql+psycopg://user:password@localhost/database',
        }):
            app = create_app('production', {
                'APP_ENV': 'production',
                'APP_MODE': 'development',
                'SECRET_KEY': 'cloud-production-mode-test-secret',
                'DATABASE_URL': 'postgresql+psycopg://user:password@localhost/database',
                'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            })

        self.assertEqual(app.config['APP_MODE'], 'cloud')

    def test_activation_is_retained_in_the_browser_session(self):
        fingerprint = 'b' * 64
        with patch('app.routes.auth.activate', return_value={
            'license_id': 45,
            'activation_token': 'signed-device-token',
        }), patch('app.routes.auth.registration_status', return_value={
            'registration_open': True,
        }):
            response = self.client.post('/auth/activate', data={
                'license_key': 'one-time-license-key',
                'device_fingerprint': fingerprint,
            })

        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as browser_session:
            self.assertTrue(browser_session.permanent)
            self.assertEqual(browser_session['license_id'], 45)
            self.assertEqual(browser_session['activation_token'], 'signed-device-token')
            self.assertEqual(browser_session['device_fingerprint'], fingerprint)

    def test_activation_cookies_are_secure_and_http_only_in_production(self):
        app = create_app('production', {
            'APP_ENV': 'production',
            'APP_MODE': 'cloud',
            'TESTING': True,
            'SECRET_KEY': 'secure-activation-cookie-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': True,
            'WTF_CSRF_ENABLED': False,
        })
        client = app.test_client()
        with patch('app.routes.auth.activate', return_value={
            'license_id': 45,
            'edition': 'cloud',
            'activation_token': 'signed-device-token',
        }), patch('app.routes.auth.registration_status', return_value={
            'registration_open': False,
        }):
            response = client.post('/auth/activate', data={
                'license_key': 'one-time-license-key',
            })

        cookies = response.headers.getlist('Set-Cookie')
        for cookie_name in (
            'khata_activation_token',
            'khata_license_key',
            'khata_license_id',
        ):
            cookie_header = next(cookie for cookie in cookies if cookie.startswith(cookie_name + '='))
            self.assertIn('Secure', cookie_header)
            self.assertIn('HttpOnly', cookie_header)

    def test_local_executable_recovers_activation_after_browser_session_is_cleared(self):
        with TemporaryDirectory() as data_dir:
            app = create_app('local', {
                'APP_ENV': 'local',
                'APP_MODE': 'local',
                'TESTING': True,
                'SECRET_KEY': 'local-activation-test-secret',
                'SQLALCHEMY_DATABASE_URI': 'sqlite://',
                'DATA_DIR': data_dir,
                'LICENSE_CONFIG_PATH': f'{data_dir}/license.json',
                'SESSION_COOKIE_SECURE': False,
                'WTF_CSRF_ENABLED': False,
            })
            client = app.test_client()
            with patch('app.routes.auth.activate', return_value={
                'license_id': 46,
                'edition': 'local',
                'activation_token': 'saved-local-token',
            }), patch('app.routes.auth.registration_status', return_value={
                'registration_open': False,
            }):
                activated = client.post('/auth/activate', data={
                    'license_key': 'local-license-key',
                    'device_fingerprint': 'c' * 64,
                })
                self.assertEqual(activated.status_code, 302)
                with client.session_transaction() as browser_session:
                    browser_session.clear()
                login_page = client.get('/auth/login')

            self.assertEqual(login_page.status_code, 200)
            with app.test_request_context('/'):
                from app.services.license_client import activation_token
                self.assertEqual(activation_token(), 'saved-local-token')

    def test_local_login_offers_reactivation_for_an_invalid_saved_license(self):
        app = create_app('local', {
            'APP_ENV': 'local',
            'APP_MODE': 'local',
            'TESTING': True,
            'SECRET_KEY': 'invalid-local-activation-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        with patch('app.routes.auth.activation_token', return_value='stale-token'), \
                patch('app.routes.auth.license_key', return_value=None), \
                patch('app.routes.auth.license_id', return_value=46), \
                patch('app.routes.auth.registration_status', side_effect=LicenseServiceError(
                    'Activate this PC with a valid license before registering.',
                    status_code=403,
                )):
            response = app.test_client().get('/auth/login')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Activate this PC or enter another license key', response.data)


if __name__ == '__main__':
    unittest.main()
