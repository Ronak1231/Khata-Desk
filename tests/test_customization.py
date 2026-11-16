import json
import unittest
from datetime import date
from io import BytesIO
from unittest.mock import patch

from PIL import Image
from sqlalchemy import inspect, text

from app import create_app
from app.extensions import db
from app.models import (
    AccountGroup, Company, Customer, Ledger, StockItem, StockTransaction,
    StockGroup, Supplier, Unit, User, Voucher, VoucherLine,
)
from app.models.audit import AuditLog
from app.services.customization_service import DEFAULT_INVOICE_LAYOUT, invoice_layout_from_form
from app.models import CustomField, CustomFieldValue
from app.services.custom_field_service import validate_custom_values, values_for_records
from app.services.accounting_service import AccountingService
from app.services.phone_service import country_calling_codes, phone_from_form
from app.services.seed_service import _ensure_tenant_columns, ensure_license_company


class CompanyCustomizationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('production', {
            'APP_ENV': 'production',
            'TESTING': True,
            'SECRET_KEY': 'customization-test-secret',
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'SESSION_COOKIE_SECURE': False,
            'WTF_CSRF_ENABLED': False,
        })
        self.context = self.app.app_context()
        self.context.push()
        self.company = ensure_license_company(101, 'Company One')
        self.other_company = ensure_license_company(202, 'Company Two')
        self.admin = self._user('admin@example.com', 101, True)
        self.staff = self._user('staff@example.com', 101, False)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    @staticmethod
    def _user(email, license_id, is_admin):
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

    def _client(self, user):
        client = self.app.test_client()
        with client.session_transaction() as browser_session:
            browser_session['_user_id'] = str(user.id)
            browser_session['_fresh'] = True
            browser_session['license_access_token'] = 'test-access-token'
            browser_session['license_id'] = user.license_id
        return client

    def test_company_settings_are_admin_only_and_license_scoped(self):
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            page = client.get('/settings/')
            response = client.post('/settings/', data={
                'action': 'company',
                'name': 'Updated Company',
                'address': '12 Main Street',
                'gstin': '27ABCDE1234F1Z5',
                'state': 'Maharashtra',
                'state_code': '27',
            })

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Page structure', page.data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Company.query.filter_by(license_id=101).one().name, 'Updated Company')
        self.assertEqual(Company.query.filter_by(license_id=101).one().gstin, '27ABCDE1234F1Z5')
        self.assertEqual(Company.query.filter_by(license_id=202).one().name, 'Company Two')

        staff_client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            response = staff_client.get('/settings/')
        self.assertEqual(response.status_code, 403)

    def test_theme_and_invoice_layout_persist(self):
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            theme_response = client.post('/settings/', data={
                'action': 'appearance',
                'ui_theme': 'forest',
                'animations_enabled': 'on',
                'ribbon_color': '#123456',
                'background_color': '#abcdef',
            })
            self.assertEqual(theme_response.status_code, 302)
            settings = self.company.settings
            self.assertEqual(settings.ui_theme, 'forest')
            self.assertTrue(settings.animations_enabled)
            self.assertEqual(settings.ribbon_color, '#123456')
            self.assertEqual(settings.background_color, '#abcdef')

            order = list(reversed(list(DEFAULT_INVOICE_LAYOUT['order'])))
            invoice_response = client.post('/settings/', data={
                'action': 'invoice',
                'section_order': json.dumps(order),
                'invoice_title': 'GST TAX INVOICE',
                'invoice_footer': 'Thank you for your business',
                'margin_top': '12',
                'margin_right': '15',
                'margin_bottom': '20',
                'margin_left': '15',
                'invoice_accent': '#24845b',
                'title_alignment': 'left',
            })
        self.assertEqual(invoice_response.status_code, 302)
        layout = json.loads(self.company.settings.invoice_layout)
        self.assertEqual(layout['order'], order)
        self.assertEqual(layout['margin_left'], 15)
        self.assertEqual(layout['title_alignment'], 'left')
        self.assertEqual(layout['accent'], '#24845b')

    def test_appearance_rejects_invalid_custom_colors(self):
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            response = client.post('/settings/', data={
                'action': 'appearance',
                'ui_theme': 'forest',
                'ribbon_color': 'red',
                'background_color': '#ffffff',
            })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.company.settings.ribbon_color, '#1e293b')

    def test_logo_is_stored_in_company_database_and_served_to_that_tenant(self):
        first_image = BytesIO()
        Image.new('RGB', (8, 8), 'green').save(first_image, format='PNG')
        second_image = BytesIO()
        Image.new('RGB', (12, 8), 'blue').save(second_image, format='PNG')
        signature_image = BytesIO()
        Image.new('RGBA', (24, 8), 'black').save(signature_image, format='PNG')
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            response = client.post('/settings/', data={
                'action': 'company',
                'name': 'Company One',
                'logo': (BytesIO(first_image.getvalue()), 'first-logo.png'),
            }, content_type='multipart/form-data')
            self.assertEqual(response.status_code, 302)
            replacement_response = client.post('/settings/', data={
                'action': 'company',
                'name': 'Company One',
                'logo': (BytesIO(second_image.getvalue()), 'replacement-logo.png'),
                'signature': (BytesIO(signature_image.getvalue()), 'signature.png'),
            }, content_type='multipart/form-data')
            logo_response = client.get('/settings/logo')
            signature_response = client.get('/settings/signature')

        self.assertEqual(replacement_response.status_code, 302)
        self.assertEqual(logo_response.status_code, 200)
        self.assertEqual(logo_response.mimetype, 'image/png')
        self.assertEqual(logo_response.data, second_image.getvalue())
        self.assertIn('no-store', logo_response.headers['Cache-Control'])
        self.assertEqual(self.company.settings.logo_mimetype, 'image/png')
        self.assertEqual(signature_response.status_code, 200)
        self.assertEqual(signature_response.data, signature_image.getvalue())
        self.assertIn('no-store', signature_response.headers['Cache-Control'])
        staff_client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            staff_logo_response = staff_client.get('/settings/logo')
        self.assertEqual(staff_logo_response.status_code, 200)
        self.assertEqual(staff_logo_response.data, second_image.getvalue())

    def test_settings_subtabs_and_product_dropdown_values_are_company_scoped(self):
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            page = client.get('/settings/?tab=product-values')
            unit_response = client.post('/settings/', data={
                'action': 'master_values',
                'value_type': 'unit',
                'name': 'Kilogram',
                'symbol': 'KG',
            })
            group_response = client.post('/settings/', data={
                'action': 'master_values',
                'value_type': 'stock_group',
                'name': 'Raw Materials',
            })
            product_page = client.get('/masters/items/create')

        self.assertIn(b'id="panel-product-values" role="tabpanel" aria-labelledby="tab-product-values"', page.data)
        self.assertIn(b'show active', page.data)
        self.assertEqual(unit_response.status_code, 302)
        self.assertEqual(group_response.status_code, 302)
        self.assertIn(b'Kilogram (KG)', product_page.data)
        self.assertIn(b'Raw Materials', product_page.data)
        self.assertEqual(Unit.query.filter_by(company_id=self.company.id, symbol='KG').count(), 1)
        self.assertEqual(StockGroup.query.filter_by(company_id=self.company.id, name='Raw Materials').count(), 1)
        self.assertEqual(Unit.query.filter_by(company_id=self.other_company.id, symbol='KG').count(), 0)

    def test_existing_database_schema_adds_signature_and_customer_country_columns(self):
        db.session.execute(text('ALTER TABLE company_settings DROP COLUMN signature_data'))
        db.session.execute(text('ALTER TABLE company_settings DROP COLUMN signature_mimetype'))
        db.session.execute(text('ALTER TABLE customers DROP COLUMN country'))
        db.session.commit()

        _ensure_tenant_columns()

        settings_columns = {column['name'] for column in inspect(db.engine).get_columns('company_settings')}
        customer_columns = {column['name'] for column in inspect(db.engine).get_columns('customers')}
        self.assertIn('signature_data', settings_columns)
        self.assertIn('signature_mimetype', settings_columns)
        self.assertIn('country', customer_columns)

    def test_existing_database_schema_adds_password_change_flag_to_users(self):
        db.session.execute(text('ALTER TABLE users DROP COLUMN must_change_password'))
        db.session.commit()

        _ensure_tenant_columns()

        user_columns = {column['name'] for column in inspect(db.engine).get_columns('users')}
        self.assertIn('must_change_password', user_columns)
        self.assertFalse(db.session.get(User, self.admin.id).must_change_password)

    def test_customer_business_details_are_saved_and_synced_to_ledger(self):
        client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            form_page = client.get('/masters/customers/create')
            response = client.post('/masters/customers/create', data={
                'name': 'Acme Sample Traders',
                'contact_person': 'Jordan Example',
                'gstin': '27aaaaa0000a1z5',
                'pan': 'aaaaa0000a',
                'email': 'accounts@example.invalid',
                'phone_country_region': 'IN',
                'phone_local': '9876543210',
                'mobile_country_region': 'US',
                'mobile_local': '(202) 555-0123',
                'address': '10 Example Road',
                'city': 'Sample City',
                'state': 'Maharashtra',
                'state_code': '27',
                'pincode': '400001',
                'country': 'India',
                'shipping_address': 'Warehouse 4, Sample Industrial Park',
                'credit_days': '45',
                'credit_limit': '125000.50',
            })

        customer = Customer.query.filter_by(company_id=self.company.id, name='Acme Sample Traders').one()
        self.assertEqual(response.status_code, 302)
        self.assertIn(b'Country calling code', form_page.data)
        self.assertIn(b'style="flex: 0 0 180px; width: 180px"', form_page.data)
        self.assertEqual(customer.contact_person, 'Jordan Example')
        self.assertEqual(customer.gstin, '27AAAAA0000A1Z5')
        self.assertEqual(customer.pan, 'AAAAA0000A')
        self.assertEqual(customer.phone, '+919876543210')
        self.assertEqual(customer.mobile, '+12025550123')
        self.assertEqual(customer.pincode, '400001')
        self.assertEqual(customer.shipping_address, 'Warehouse 4, Sample Industrial Park')
        self.assertEqual(customer.credit_days, 45)
        self.assertEqual(customer.credit_limit, 125000.50)
        self.assertEqual(customer.ledger.pan, 'AAAAA0000A')
        self.assertEqual(customer.ledger.credit_days, 45)
        self.assertEqual(customer.ledger.credit_limit, 125000.50)

    def test_invoice_layout_rejects_missing_or_duplicate_sections(self):
        with self.assertRaises(ValueError):
            invoice_layout_from_form({
                'section_order': '["heading", "heading"]',
                'invoice_title': 'Invoice',
                'invoice_footer': 'Footer',
            })

    def test_admin_defined_fields_render_on_forms_and_store_tenant_scoped_values(self):
        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            response = client.post('/settings/', data={
                'action': 'custom_field',
                'entity_type': 'customer',
                'label': 'Account tier',
                'field_type': 'dropdown',
                'options': 'Gold\nSilver',
                'include_in_pdf': 'on',
            })
            self.assertEqual(response.status_code, 302)
            settings_page = client.get('/settings/')
            customer_form = client.get('/masters/customers/create')

        self.assertEqual(settings_page.status_code, 200)
        self.assertEqual(customer_form.status_code, 200)
        self.assertIn(b'Account tier', customer_form.data)
        self.assertIn(b'Gold', customer_form.data)
        field = CustomField.query.filter_by(company_id=self.company.id, entity_type='customer').one()
        values = validate_custom_values(
            {'custom_field_' + str(field.id): 'Gold'},
            self.company.id,
            'customer',
        )
        db.session.add(CustomFieldValue(
            company_id=self.company.id,
            field_id=field.id,
            entity_type='customer',
            record_id=50,
            value=values[0][1],
        ))
        db.session.commit()
        self.assertEqual(
            values_for_records(self.company.id, 'customer', [50], pdf_only=True)[50],
            [('Account tier', 'Gold')],
        )
        self.assertEqual(values_for_records(self.other_company.id, 'customer', [50]), {})

    def test_custom_field_values_are_validated_by_type(self):
        number_field = CustomField(
            company_id=self.company.id,
            entity_type='product',
            key='batch_weight',
            label='Batch weight',
            field_type='number',
        )
        date_field = CustomField(
            company_id=self.company.id,
            entity_type='voucher',
            key='delivery_date',
            label='Delivery date',
            field_type='date',
        )
        db.session.add_all([number_field, date_field])
        db.session.flush()

        self.assertEqual(
            validate_custom_values(
                {'custom_field_' + str(number_field.id): '12.50'},
                self.company.id,
                'product',
            )[0][1],
            '12.50',
        )
        with self.assertRaisesRegex(ValueError, 'valid number'):
            validate_custom_values(
                {'custom_field_' + str(number_field.id): 'twelve'},
                self.company.id,
                'product',
            )
        with self.assertRaisesRegex(ValueError, 'valid date'):
            validate_custom_values(
                {'custom_field_' + str(date_field.id): 'not-a-date'},
                self.company.id,
                'voucher',
            )

    def test_customer_and_product_forms_save_custom_values(self):
        customer_field = CustomField(
            company_id=self.company.id,
            entity_type='customer',
            key='account_tier',
            label='Account tier',
            field_type='text',
        )
        product_field = CustomField(
            company_id=self.company.id,
            entity_type='product',
            key='batch_code',
            label='Batch code',
            field_type='text',
        )
        unit = Unit(company_id=self.company.id, name='Each', symbol='EA')
        db.session.add_all([customer_field, product_field, unit])
        db.session.commit()

        client = self._client(self.admin)
        license_response = {'user': {'license_id': 101, 'is_admin': True}}
        with patch('app.services.license_client.api_request', return_value=license_response):
            customer_response = client.post('/masters/customers/create', data={
                'name': 'Custom Field Customer',
                'gstin': '',
                'address': '',
                'state': 'Maharashtra',
                'state_code': '27',
                'email': '',
                'phone': '',
                f'custom_field_{customer_field.id}': 'Preferred account',
            })
            product_response = client.post('/masters/items/create', data={
                'name': 'Custom Field Product',
                'sku': 'CF-1',
                'hsn_sac': '1001',
                'unit_id': str(unit.id),
                'group_id': '',
                'purchase_rate': '10',
                'selling_rate': '15',
                'gst_rate': '5',
                'opening_qty': '0',
                f'custom_field_{product_field.id}': 'BATCH-007',
            })

        self.assertEqual(customer_response.status_code, 302)
        self.assertEqual(product_response.status_code, 302)
        customer = next(customer for customer in self.company_customers() if customer.name == 'Custom Field Customer')
        product = next(item for item in self.company_products() if item.name == 'Custom Field Product')
        self.assertEqual(
            values_for_records(self.company.id, 'customer', [customer.id])[customer.id],
            [('Account tier', 'Preferred account')],
        )
        self.assertEqual(
            values_for_records(self.company.id, 'product', [product.id])[product.id],
            [('Batch code', 'BATCH-007')],
        )
        with patch('app.services.license_client.api_request', return_value=license_response):
            customer_form = client.get('/masters/customers/create')
        self.assertIn(b'India (+91)', customer_form.data)
        self.assertIn(b'+1', customer_form.data)
        self.assertGreaterEqual(len(country_calling_codes()), 200)
        self.assertEqual(phone_from_form({
            'phone_country_region': 'US',
            'phone_local': '(202) 555-0123',
        }), '+12025550123')
        with self.assertRaisesRegex(ValueError, 'valid phone number'):
            phone_from_form({
                'phone_country_region': 'US',
                'phone_local': '123',
            })
        with patch('app.services.license_client.api_request', return_value=license_response):
            customers_page = client.get('/masters/customers')
            suppliers_page = client.get('/masters/suppliers')
            products_page = client.get('/masters/items')
            vouchers_page = client.get('/vouchers/')
        self.assertIn(b'Search customers', customers_page.data)
        self.assertIn(b'Search suppliers', suppliers_page.data)
        self.assertIn(b'Search products', products_page.data)
        self.assertIn(b'Search vouchers', vouchers_page.data)
        with patch('app.services.license_client.api_request', return_value=license_response):
            edit_customer_response = client.post(
                f'/masters/custom-fields/customer/{customer.id}',
                data={f'custom_field_{customer_field.id}': 'Priority account'},
            )
        self.assertEqual(edit_customer_response.status_code, 302)
        self.assertEqual(
            values_for_records(self.company.id, 'customer', [customer.id])[customer.id],
            [('Account tier', 'Priority account')],
        )

    def test_any_company_user_can_edit_customers_and_products(self):
        unit = Unit(company_id=self.company.id, name='Each', symbol='EA')
        debtors = AccountGroup(company_id=self.company.id, name='Sundry Debtors', nature='Asset')
        db.session.add_all([unit, debtors])
        db.session.flush()
        ledger = Ledger(company_id=self.company.id, group_id=debtors.id, name='Before Edit')
        db.session.add(ledger)
        db.session.flush()
        customer = Customer(
            company_id=self.company.id,
            ledger_id=ledger.id,
            name='Before Edit',
            state='Maharashtra',
            state_code='27',
        )
        item = StockItem(
            company_id=self.company.id,
            unit_id=unit.id,
            name='Old Product',
            purchase_rate=10,
            selling_rate=15,
            gst_rate=5,
            opening_qty=2,
        )
        db.session.add_all([customer, item])
        db.session.commit()
        client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            customer_page = client.get(f'/masters/customers/{customer.id}/edit')
            customer_response = client.post(f'/masters/customers/{customer.id}/edit', data={
                'name': 'Updated Customer',
                'gstin': '27ABCDE1234F1Z5',
                'state': 'Gujarat',
                'state_code': '24',
                'phone': '1234567890',
                'email': 'updated@example.com',
                'address': 'Updated address',
            })
            item_page = client.get(f'/masters/items/{item.id}/edit')
            item_response = client.post(f'/masters/items/{item.id}/edit', data={
                'name': 'Updated Product',
                'sku': 'UP-1',
                'hsn_sac': '1234',
                'unit_id': str(unit.id),
                'group_id': '',
                'purchase_rate': '12.50',
                'selling_rate': '20.00',
                'gst_rate': '18',
                'opening_qty': '3.000',
            })

        self.assertEqual(customer_page.status_code, 200)
        self.assertEqual(item_page.status_code, 200)
        self.assertEqual(customer_response.status_code, 302)
        self.assertEqual(item_response.status_code, 302)
        self.assertEqual(customer.name, 'Updated Customer')
        self.assertEqual(ledger.name, 'Updated Customer')
        self.assertEqual(ledger.state_code, '24')
        self.assertEqual(item.name, 'Updated Product')
        self.assertEqual(item.purchase_rate, 12.50)
        self.assertEqual(item.opening_value, 37.50)

    def test_only_admin_can_remove_and_restore_parties_and_products(self):
        debtors = AccountGroup(company_id=self.company.id, name='Sundry Debtors', nature='Asset')
        creditors = AccountGroup(company_id=self.company.id, name='Sundry Creditors', nature='Liability')
        db.session.add_all([debtors, creditors])
        db.session.flush()
        customer_ledger = Ledger(company_id=self.company.id, group_id=debtors.id, name='Archive Customer')
        supplier_ledger = Ledger(company_id=self.company.id, group_id=creditors.id, name='Archive Supplier')
        unit = Unit(company_id=self.company.id, name='Each', symbol='EA')
        db.session.add_all([customer_ledger, supplier_ledger, unit])
        db.session.flush()
        customer = Customer(company_id=self.company.id, ledger_id=customer_ledger.id, name='Archive Customer')
        supplier = Supplier(company_id=self.company.id, ledger_id=supplier_ledger.id, name='Archive Supplier')
        item = StockItem(company_id=self.company.id, unit_id=unit.id, name='Archive Product')
        db.session.add_all([customer, supplier, item])
        db.session.commit()

        records = [
            ('/masters/customers', f'/masters/customers/{customer.id}/remove', b'Archive Customer'),
            ('/masters/suppliers', f'/masters/suppliers/{supplier.id}/remove', b'Archive Supplier'),
            ('/masters/items', f'/masters/items/{item.id}/remove', b'Archive Product'),
        ]
        staff_client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            for list_url, remove_url, record_name in records:
                page = staff_client.get(list_url)
                self.assertEqual(page.status_code, 200)
                self.assertNotIn(b'>Remove<', page.data)
                self.assertEqual(staff_client.post(remove_url).status_code, 403)

        admin_client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            for _, remove_url, _ in records:
                self.assertEqual(admin_client.post(remove_url).status_code, 302)

            self.assertEqual(admin_client.get('/masters/customers').status_code, 200)
            self.assertEqual(admin_client.get('/masters/suppliers').status_code, 200)
            self.assertEqual(admin_client.get('/masters/items').status_code, 200)
            for _, remove_url, _ in records:
                self.assertEqual(admin_client.post(remove_url).status_code, 302)

        self.assertTrue(customer.is_active)
        self.assertTrue(customer_ledger.is_active)
        self.assertTrue(supplier.is_active)
        self.assertTrue(supplier_ledger.is_active)
        self.assertTrue(item.is_active)
        self.assertEqual(AuditLog.query.filter_by(action='DELETE').count(), 3)
        self.assertEqual(AuditLog.query.filter_by(action='RESTORE').count(), 3)

    def test_only_admin_can_cancel_sales_invoice_and_history_is_retained(self):
        debtors = AccountGroup(company_id=self.company.id, name='Sundry Debtors', nature='Asset')
        db.session.add(debtors)
        db.session.flush()
        customer_ledger = Ledger(company_id=self.company.id, group_id=debtors.id, name='Cancel Customer')
        db.session.add(customer_ledger)
        db.session.flush()
        customer = Customer(company_id=self.company.id, ledger_id=customer_ledger.id, name='Cancel Customer')
        unit = Unit(company_id=self.company.id, name='Each', symbol='EA')
        db.session.add_all([customer, unit])
        db.session.flush()
        item = StockItem(company_id=self.company.id, unit_id=unit.id, name='Cancel Product')
        db.session.add(item)
        db.session.commit()

        sales_ledger = Ledger.query.filter_by(company_id=self.company.id, name='Sales Account').one()
        voucher = AccountingService.post_voucher(
            company_id=self.company.id,
            voucher_type='Sales',
            voucher_number='INV-CANCEL-1',
            voucher_date=date.today(),
            lines=[
                {
                    'ledger_id': sales_ledger.id,
                    'credit': '25',
                    'amount': '25',
                    'item_id': item.id,
                    'quantity': '1',
                    'unit_id': unit.id,
                    'rate': '25',
                },
                {'ledger_id': customer_ledger.id, 'debit': '25'},
            ],
            party_ledger_id=customer_ledger.id,
            user_id=self.staff.id,
            stock_lines=[{
                'item_id': item.id,
                'movement_type': 'OUT',
                'quantity': '1',
                'rate': '25',
                'amount': '25',
            }],
        )

        staff_client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            staff_page = staff_client.get(f'/vouchers/{voucher.id}')
            denied = staff_client.post(f'/vouchers/{voucher.id}/cancel')
        self.assertEqual(denied.status_code, 403)
        self.assertNotIn(b'Cancel Invoice', staff_page.data)

        admin_client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            admin_page = admin_client.get(f'/vouchers/{voucher.id}')
            response = admin_client.post(f'/vouchers/{voucher.id}/cancel')
        self.assertIn(b'Cancel Invoice', admin_page.data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(voucher.status, 'Cancelled')
        self.assertEqual(VoucherLine.query.filter_by(voucher_id=voucher.id).count(), 2)
        self.assertEqual(StockTransaction.query.filter_by(voucher_id=voucher.id).count(), 1)
        self.assertEqual(AuditLog.query.filter_by(action='CANCEL', entity_id=voucher.id).count(), 1)

    def test_customer_phone_number_must_be_valid_for_selected_country(self):
        client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            invalid_response = client.post('/masters/customers/create', data={
                'name': 'Invalid Phone Customer',
                'state': 'Maharashtra',
                'state_code': '27',
                'phone_country_region': 'US',
                'phone_local': '123',
            }, follow_redirects=True)
            valid_response = client.post('/masters/customers/create', data={
                'name': 'Valid Phone Customer',
                'state': 'Maharashtra',
                'state_code': '27',
                'phone_country_region': 'US',
                'phone_local': '(202) 555-0123',
            })

        self.assertIn(b'valid phone number for the selected country', invalid_response.data)
        customer = Customer.query.filter_by(name='Valid Phone Customer', company_id=self.company.id).one()
        self.assertEqual(customer.phone, '+12025550123')
        self.assertEqual(valid_response.status_code, 302)

    def test_only_admin_can_edit_sales_invoice_and_edit_replaces_accounting_and_stock_lines(self):
        debtors = AccountGroup(company_id=self.company.id, name='Sundry Debtors', nature='Asset')
        db.session.add(debtors)
        db.session.flush()
        customer_ledger = Ledger(company_id=self.company.id, group_id=debtors.id, name='Invoice Customer')
        db.session.add(customer_ledger)
        db.session.flush()
        customer = Customer(
            company_id=self.company.id,
            ledger_id=customer_ledger.id,
            name='Invoice Customer',
            state='Maharashtra',
            state_code='27',
        )
        unit = Unit(company_id=self.company.id, name='Each', symbol='EA')
        db.session.add_all([customer, unit])
        db.session.flush()
        item = StockItem(
            company_id=self.company.id,
            unit_id=unit.id,
            name='Invoice Product',
            purchase_rate=10,
            selling_rate=10,
            gst_rate=0,
        )
        db.session.add(item)
        db.session.commit()

        sales_ledger = Ledger.query.filter_by(company_id=self.company.id, name='Sales Account').one()
        voucher = AccountingService.post_voucher(
            company_id=self.company.id,
            voucher_type='Sales',
            voucher_number='INV-EDIT-1',
            voucher_date=date.today(),
            lines=[
                {'ledger_id': sales_ledger.id, 'credit': '10', 'amount': '10', 'item_id': item.id,
                 'quantity': '1', 'unit_id': unit.id, 'rate': '10'},
                {'ledger_id': customer_ledger.id, 'debit': '10'},
            ],
            party_ledger_id=customer_ledger.id,
            user_id=self.staff.id,
            stock_lines=[{
                'item_id': item.id,
                'movement_type': 'OUT',
                'quantity': '1',
                'rate': '10',
                'amount': '10',
            }],
        )
        self.assertEqual(StockTransaction.query.filter_by(voucher_id=voucher.id).one().quantity, 1)

        staff_client = self._client(self.staff)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': False},
        }):
            denied = staff_client.get(f'/vouchers/{voucher.id}/edit')
        self.assertEqual(denied.status_code, 403)

        admin_client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            edit_page = admin_client.get(f'/vouchers/{voucher.id}/edit')
            response = admin_client.post(f'/vouchers/{voucher.id}/edit', data={
                'customer_id': str(customer.id),
                'voucher_date': date.today().isoformat(),
                'reference_no': 'REF-EDIT',
                'narration': 'Updated invoice',
                'item_id[]': [str(item.id)],
                'quantity[]': ['3'],
                'rate[]': ['25'],
            })

        self.assertEqual(edit_page.status_code, 200)
        self.assertIn(b'Save Invoice Changes', edit_page.data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(voucher.reference_no, 'REF-EDIT')
        self.assertEqual(voucher.narration, 'Updated invoice')
        self.assertEqual(voucher.subtotal, 75)
        self.assertEqual(voucher.total_amount, 75)
        self.assertEqual(len(voucher.lines), 2)
        stock_transaction = StockTransaction.query.filter_by(voucher_id=voucher.id).one()
        self.assertEqual(stock_transaction.quantity, 3)
        self.assertEqual(stock_transaction.amount, 75)

    def test_sales_invoice_custom_fields_are_saved_and_shown_in_the_pdf_form_ui(self):
        field = CustomField(
            company_id=self.company.id,
            entity_type='voucher',
            key='purchase_order',
            label='Purchase order',
            field_type='text',
            include_in_pdf=True,
        )
        group = AccountGroup(company_id=self.company.id, name='Custom test', nature='Asset')
        db.session.add_all([field, group])
        db.session.flush()
        debit_ledger = Ledger(company_id=self.company.id, group_id=group.id, name='Invoice debtor')
        credit_ledger = Ledger(company_id=self.company.id, group_id=group.id, name='Invoice income')
        db.session.add_all([debit_ledger, credit_ledger])
        db.session.commit()

        values = validate_custom_values(
            {f'custom_field_{field.id}': 'PO-1001'},
            self.company.id,
            'voucher',
        )
        voucher = AccountingService.post_voucher(
            company_id=self.company.id,
            voucher_type='Sales',
            voucher_number='INV-TEST-1',
            voucher_date=date.today(),
            lines=[
                {'ledger_id': debit_ledger.id, 'debit': '25', 'credit': '0'},
                {'ledger_id': credit_ledger.id, 'debit': '0', 'credit': '25'},
            ],
            party_ledger_id=debit_ledger.id,
            custom_field_values=values,
        )
        self.assertEqual(
            values_for_records(self.company.id, 'voucher', [voucher.id], pdf_only=True)[voucher.id],
            [('Purchase order', 'PO-1001')],
        )

        client = self._client(self.admin)
        with patch('app.services.license_client.api_request', return_value={
            'user': {'license_id': 101, 'is_admin': True},
        }):
            form_response = client.get('/vouchers/sales/create')
        self.assertEqual(form_response.status_code, 200)
        self.assertIn(b'Purchase order', form_response.data)

    def test_add_customer_stays_in_app_and_returns_to_parties_in_local_and_cloud_modes(self):
        client = self._client(self.admin)
        original_mode = self.app.config.get('APP_MODE')
        try:
            for mode in ('local', 'cloud'):
                with self.subTest(mode=mode):
                    self.app.config['APP_MODE'] = mode
                    with patch('app.services.license_client.api_request', return_value={
                        'user': {'license_id': 101, 'is_admin': True, 'license_edition': mode},
                    }):
                        invoice_response = client.get('/vouchers/sales/create')
                        self.assertEqual(invoice_response.status_code, 200)
                        self.assertIn(b'href="/masters/customers/create">+ Add Customer</a>', invoice_response.data)

                        create_response = client.post('/masters/customers/create', data={
                            'name': f'{mode.title()} Customer',
                            'state': 'Maharashtra',
                            'state_code': '27',
                        })
                    self.assertEqual(create_response.status_code, 302)
                    self.assertEqual(create_response.headers['Location'], '/masters/customers')
        finally:
            self.app.config['APP_MODE'] = original_mode

    def company_customers(self):
        from app.models import Customer
        return Customer.query.filter_by(company_id=self.company.id).all()

    def company_products(self):
        from app.models import StockItem
        return StockItem.query.filter_by(company_id=self.company.id).all()


if __name__ == '__main__':
    unittest.main()
