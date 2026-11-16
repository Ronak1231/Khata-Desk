import os
from decimal import Decimal
from datetime import date
from sqlalchemy import inspect, text
from sqlalchemy import LargeBinary
from app.extensions import db
from app.models import (
    User, Role, Permission, Company, FinancialYear, CompanySettings,
    AccountGroup, Ledger, VoucherType, Customer, Supplier,
    StockGroup, Unit, Warehouse, StockItem, TaxRate, GSTConfig
)
from app.services.accounting_service import AccountingService


def seed_database(app):
    """Seed initial company, chart of accounts, users, masters and sample invoice data."""
    with app.app_context():
        db.create_all()
        _ensure_tenant_columns()
        _ensure_license_scoped_user_identity()
        if app.config.get('APP_MODE') in {'cloud', 'local'} or app.config.get('APP_ENV') == 'production':
            return

        # 1. Admin User
        admin_email = os.environ.get('ADMIN_EMAIL', 'admin@vyaparbook.com').strip().lower()
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email=admin_email,
                full_name='System Administrator',
                is_admin=True,
                is_active=True
            )
            db.session.add(admin)
            db.session.flush()
        elif admin.email == 'admin@vyaparbook.com' and admin_email != admin.email:
            email_owner = User.query.filter_by(email=admin_email).first()
            if not email_owner:
                admin.email = admin_email

        # 2. Default demo company uses fictional information only.
        company = Company.query.filter(
            Company.name.in_(['SAMPLE BUSINESS', 'AGARWAL STONE WORKS'])
        ).first()
        if not company:
            company = Company(
                name='SAMPLE BUSINESS',
                mailing_name='SAMPLE BUSINESS',
                address='123 Example Road, Sample City',
                state='Maharashtra',
                state_code='27',
                country='India',
                pin_code='400001',
                phone='+912200000000',
                email='info@example.invalid',
                website='https://example.invalid',
                gstin='27AAAAA0000A1Z5',
                pan='AAAAA0000A',
                currency_symbol='₹',
                currency_name='INR',
                bank_name='Sample Bank',
                bank_account_no='00000000000000',
                bank_ifsc='SAMP0000000',
                bank_branch='Sample Branch',
            )
            db.session.add(company)
            db.session.flush()

            # Financial Year
            fy = FinancialYear(
                company_id=company.id,
                label='2026-27',
                start_date=date(2026, 4, 1),
                end_date=date(2027, 3, 31),
                is_active=True
            )
            db.session.add(fy)

            # Settings
            settings = CompanySettings(
                company_id=company.id,
                enable_gst=True,
                enable_godowns=True,
                enable_billwise=True
            )
            db.session.add(settings)

            # Tax Rates
            tax_rates = [
                TaxRate(company_id=company.id, name='GST 5%', rate=Decimal('5.00'), cgst_rate=Decimal('2.50'), sgst_rate=Decimal('2.50'), igst_rate=Decimal('5.00')),
                TaxRate(company_id=company.id, name='GST 12%', rate=Decimal('12.00'), cgst_rate=Decimal('6.00'), sgst_rate=Decimal('6.00'), igst_rate=Decimal('12.00')),
                TaxRate(company_id=company.id, name='GST 18%', rate=Decimal('18.00'), cgst_rate=Decimal('9.00'), sgst_rate=Decimal('9.00'), igst_rate=Decimal('18.00')),
                TaxRate(company_id=company.id, name='GST 28%', rate=Decimal('28.00'), cgst_rate=Decimal('14.00'), sgst_rate=Decimal('14.00'), igst_rate=Decimal('28.00')),
            ]
            db.session.add_all(tax_rates)

            # Account Groups
            assets = AccountGroup(company_id=company.id, name='Assets', nature='Asset', is_system=True)
            liabilities = AccountGroup(company_id=company.id, name='Liabilities', nature='Liability', is_system=True)
            income = AccountGroup(company_id=company.id, name='Income', nature='Income', is_system=True)
            expenses = AccountGroup(company_id=company.id, name='Expenses', nature='Expense', is_system=True)
            db.session.add_all([assets, liabilities, income, expenses])
            db.session.flush()

            cur_assets = AccountGroup(company_id=company.id, name='Current Assets', parent_id=assets.id, nature='Asset')
            cur_liab = AccountGroup(company_id=company.id, name='Current Liabilities', parent_id=liabilities.id, nature='Liability')
            sales_grp = AccountGroup(company_id=company.id, name='Sales Accounts', parent_id=income.id, nature='Income')
            pur_grp = AccountGroup(company_id=company.id, name='Purchase Accounts', parent_id=expenses.id, nature='Expense')
            db.session.add_all([cur_assets, cur_liab, sales_grp, pur_grp])
            db.session.flush()

            sundry_debtors = AccountGroup(company_id=company.id, name='Sundry Debtors', parent_id=cur_assets.id, nature='Asset')
            sundry_creditors = AccountGroup(company_id=company.id, name='Sundry Creditors', parent_id=cur_liab.id, nature='Liability')
            bank_accounts = AccountGroup(company_id=company.id, name='Bank Accounts', parent_id=cur_assets.id, nature='Asset')
            cash_in_hand = AccountGroup(company_id=company.id, name='Cash-in-Hand', parent_id=cur_assets.id, nature='Asset')
            duties_taxes = AccountGroup(company_id=company.id, name='Duties & Taxes', parent_id=cur_liab.id, nature='Liability')
            db.session.add_all([sundry_debtors, sundry_creditors, bank_accounts, cash_in_hand, duties_taxes])
            db.session.flush()

            # Ledgers
            cash = Ledger(company_id=company.id, group_id=cash_in_hand.id, name='Cash', is_system=True)
            hdfc = Ledger(company_id=company.id, group_id=bank_accounts.id, name='HDFC Bank', bank_name='HDFC BANK', bank_account_no='00090119400038', bank_ifsc='HDFC0001945')
            sales_ledger = Ledger(company_id=company.id, group_id=sales_grp.id, name='Sales Account')
            pur_ledger = Ledger(company_id=company.id, group_id=pur_grp.id, name='Purchase Account')

            cgst_ledger = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Output CGST')
            sgst_ledger = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Output SGST')
            igst_ledger = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Output IGST')

            input_cgst = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Input CGST')
            input_sgst = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Input SGST')
            input_igst = Ledger(company_id=company.id, group_id=duties_taxes.id, name='Input IGST')

            # Customers
            cust1_ledger = Ledger(
                company_id=company.id, group_id=sundry_debtors.id, name='Sample Customer One',
                address='10 Example Road, Sample City', state='Maharashtra', state_code='27', gstin='27AAAAA1111A1Z1'
            )
            cust2_ledger = Ledger(
                company_id=company.id, group_id=sundry_debtors.id, name='Sample Customer Two',
                address='20 Example Avenue, Sample City', state='Maharashtra', state_code='27', gstin='27BBBBB2222B1Z2'
            )

            # Supplier
            supp1_ledger = Ledger(
                company_id=company.id, group_id=sundry_creditors.id, name='Sample Supplier One',
                address='30 Example Lane, Sample City', state='Maharashtra', state_code='27', gstin='27CCCCC3333C1Z3'
            )

            round_off_ledger = Ledger(company_id=company.id, group_id=cur_liab.id, name='Round Off')

            db.session.add_all([
                cash, hdfc, sales_ledger, pur_ledger, cgst_ledger, sgst_ledger, igst_ledger,
                input_cgst, input_sgst, input_igst, round_off_ledger, cust1_ledger, cust2_ledger, supp1_ledger
            ])
            db.session.flush()

            # Customer/Supplier profiles
            c1 = Customer(company_id=company.id, ledger_id=cust1_ledger.id, name='Sample Customer One', gstin='27AAAAA1111A1Z1', address='10 Example Road, Sample City', city='Sample City', pincode='400001', state='Maharashtra', state_code='27')
            c2 = Customer(company_id=company.id, ledger_id=cust2_ledger.id, name='Sample Customer Two', gstin='27BBBBB2222B1Z2', address='20 Example Avenue, Sample City', city='Sample City', pincode='400002', state='Maharashtra', state_code='27')
            s1 = Supplier(company_id=company.id, ledger_id=supp1_ledger.id, name='Sample Supplier One', gstin='27CCCCC3333C1Z3', address='30 Example Lane, Sample City', state='Maharashtra', state_code='27')
            db.session.add_all([c1, c2, s1])

            # Units
            u_brass = Unit(company_id=company.id, name='Brass', symbol='BRASS', decimal_places=3)
            u_nos = Unit(company_id=company.id, name='Numbers', symbol='NOS', decimal_places=0)
            u_tons = Unit(company_id=company.id, name='Tons', symbol='TON', decimal_places=3)
            db.session.add_all([u_brass, u_nos, u_tons])
            db.session.flush()

            # Warehouses
            wh_main = Warehouse(company_id=company.id, name='Main Godown', is_default=True)
            db.session.add(wh_main)
            db.session.flush()

            # Stock Groups
            sg_building = StockGroup(company_id=company.id, name='Building Material')
            db.session.add(sg_building)
            db.session.flush()

            # Stock Items
            item1 = StockItem(
                company_id=company.id, group_id=sg_building.id, unit_id=u_brass.id,
                name='CRUSHED SAND', sku='CS-01', hsn_sac='25171010',
                purchase_rate=Decimal('3000.00'), selling_rate=Decimal('3700.00'),
                gst_rate=Decimal('5.00'), opening_qty=Decimal('100.000'), opening_rate=Decimal('3000.00'), opening_value=Decimal('300000.00')
            )
            item2 = StockItem(
                company_id=company.id, group_id=sg_building.id, unit_id=u_brass.id,
                name='WASHED SAND', sku='WS-02', hsn_sac='25171010',
                purchase_rate=Decimal('3200.00'), selling_rate=Decimal('4000.00'),
                gst_rate=Decimal('5.00'), opening_qty=Decimal('50.000'), opening_rate=Decimal('3200.00'), opening_value=Decimal('160000.00')
            )
            item3 = StockItem(
                company_id=company.id, group_id=sg_building.id, unit_id=u_tons.id,
                name='AGGRAGATE 20MM', sku='AGG-20', hsn_sac='25171020',
                purchase_rate=Decimal('1500.00'), selling_rate=Decimal('2200.00'),
                gst_rate=Decimal('5.00'), opening_qty=Decimal('200.000'), opening_rate=Decimal('1500.00'), opening_value=Decimal('300000.00')
            )
            db.session.add_all([item1, item2, item3])
            db.session.flush()

            # Create sample Invoice matching uploaded sample picture
            # Item 1: 3.00 BRASS @ 3700.00 = 11,100.00
            # Item 2: 7.17 BRASS @ 3700.00 = 26,529.00
            # Total Taxable = 37,629.00
            # Output CGST 2.5% = 940.73
            # Output SGST 2.5% = 940.73
            # Round off = 0.54
            # Total Invoice = 39,511.00
            sample_lines = [
                {
                    'ledger_id': sales_ledger.id, 'debit': Decimal('0.00'), 'credit': Decimal('11100.00'),
                    'item_id': item1.id, 'quantity': Decimal('3.000'), 'unit_id': u_brass.id, 'rate': Decimal('3700.00'), 'amount': Decimal('11100.00'),
                    'hsn_sac': '25171010', 'gst_rate': Decimal('5.00'), 'cgst_rate': Decimal('2.50'), 'cgst_amount': Decimal('277.50'), 'sgst_rate': Decimal('2.50'), 'sgst_amount': Decimal('277.50')
                },
                {
                    'ledger_id': sales_ledger.id, 'debit': Decimal('0.00'), 'credit': Decimal('26529.00'),
                    'item_id': item1.id, 'quantity': Decimal('7.170'), 'unit_id': u_brass.id, 'rate': Decimal('3700.00'), 'amount': Decimal('26529.00'),
                    'hsn_sac': '25171010', 'gst_rate': Decimal('5.00'), 'cgst_rate': Decimal('2.50'), 'cgst_amount': Decimal('663.23'), 'sgst_rate': Decimal('2.50'), 'sgst_amount': Decimal('663.23')
                },
                # CGST & SGST Ledger Lines
                {'ledger_id': cgst_ledger.id, 'debit': Decimal('0.00'), 'credit': Decimal('940.73'), 'cgst_amount': Decimal('940.73')},
                {'ledger_id': sgst_ledger.id, 'debit': Decimal('0.00'), 'credit': Decimal('940.73'), 'sgst_amount': Decimal('940.73')},
                # Round Off Ledger Line
                {'ledger_id': round_off_ledger.id, 'debit': Decimal('0.00'), 'credit': Decimal('0.54')},
                # Customer Debit Line
                {'ledger_id': cust1_ledger.id, 'debit': Decimal('39511.00'), 'credit': Decimal('0.00')}
            ]

            stock_lines = [
                {'item_id': item1.id, 'warehouse_id': wh_main.id, 'movement_type': 'OUT', 'quantity': Decimal('3.000'), 'rate': Decimal('3700.00'), 'amount': Decimal('11100.00')},
                {'item_id': item1.id, 'warehouse_id': wh_main.id, 'movement_type': 'OUT', 'quantity': Decimal('7.170'), 'rate': Decimal('3700.00'), 'amount': Decimal('26529.00')},
            ]

            AccountingService.post_voucher(
                company_id=company.id,
                voucher_type='Sales',
                voucher_number='SAMPLE/26-27/001',
                voucher_date=date(2026, 9, 18),
                lines=sample_lines,
                party_ledger_id=cust1_ledger.id,
                narration='Sample sale for demonstration purposes',
                reference_no='SAMPLE-DEL-001',
                stock_lines=stock_lines,
                user_id=admin.id
            )

            db.session.commit()
            print("Database seeded successfully with default company, accounts, stock items, and sample sales invoice!")


def _ensure_tenant_columns():
    inspector = inspect(db.engine)
    user_columns = {column['name'] for column in inspector.get_columns('users')}
    if 'license_id' not in user_columns:
        db.session.execute(text('ALTER TABLE users ADD COLUMN license_id INTEGER'))
    if 'must_change_password' not in user_columns:
        db.session.execute(text(
            'ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE'
        ))

    company_columns = {column['name'] for column in inspector.get_columns('companies')}
    if 'license_id' not in company_columns:
        db.session.execute(text('ALTER TABLE companies ADD COLUMN license_id INTEGER'))
    db.session.commit()

    inspector = inspect(db.engine)
    indexes = {index['name'] for index in inspector.get_indexes('companies')}
    unique_constraints = {constraint['name'] for constraint in inspector.get_unique_constraints('companies')}
    if 'uq_companies_license_id' not in indexes and 'uq_companies_license_id' not in unique_constraints:
        db.session.execute(text(
            'CREATE UNIQUE INDEX IF NOT EXISTS uq_companies_license_id ON companies (license_id)'
        ))
        db.session.commit()

    inspector = inspect(db.engine)
    settings_columns = {column['name'] for column in inspector.get_columns('company_settings')}
    additions = {
        'ui_theme': 'VARCHAR(24)',
        'animations_enabled': 'BOOLEAN',
        'ribbon_color': "VARCHAR(7) DEFAULT '#1e293b'",
        'background_color': "VARCHAR(7) DEFAULT '#f8fafc'",
        'invoice_layout': 'TEXT',
        'logo_data': db.engine.dialect.type_compiler.process(LargeBinary()),
        'logo_mimetype': 'VARCHAR(40)',
        'signature_data': db.engine.dialect.type_compiler.process(LargeBinary()),
        'signature_mimetype': 'VARCHAR(40)',
    }
    for column_name, column_type in additions.items():
        if column_name not in settings_columns:
            db.session.execute(text(
                f'ALTER TABLE company_settings ADD COLUMN {column_name} {column_type}'
            ))
    customer_columns = {column['name'] for column in inspect(db.engine).get_columns('customers')}
    if 'country' not in customer_columns:
        db.session.execute(text("ALTER TABLE customers ADD COLUMN country VARCHAR(100) DEFAULT 'India'"))
    db.session.commit()


def _ensure_license_scoped_user_identity():
    inspector = inspect(db.engine)
    indexes = inspector.get_indexes('users')
    for index in indexes:
        if index['name'] in {'ix_users_email', 'ix_users_google_id'} and index.get('unique'):
            db.session.execute(text(f'DROP INDEX {index["name"]}'))
            db.session.execute(text(
                f'CREATE INDEX IF NOT EXISTS {index["name"]} '
                f'ON users ({index["column_names"][0]})'
            ))
    db.session.commit()


def ensure_license_company(license_id, license_name):
    company = Company.query.filter_by(license_id=license_id).first()
    if company:
        return company

    company = Company(
        license_id=license_id,
        name=(license_name or 'New Company')[:150],
        mailing_name=(license_name or 'New Company')[:150],
        state='Maharashtra',
        state_code='27',
        country='India',
        currency_symbol='₹',
        currency_name='INR',
    )
    db.session.add(company)
    db.session.flush()

    today = date.today()
    fy_start_year = today.year if today.month >= 4 else today.year - 1
    db.session.add(FinancialYear(
        company_id=company.id,
        label=f'{fy_start_year}-{str(fy_start_year + 1)[-2:]}',
        start_date=date(fy_start_year, 4, 1),
        end_date=date(fy_start_year + 1, 3, 31),
        is_active=True,
    ))
    db.session.add(CompanySettings(company_id=company.id))

    asset = AccountGroup(company_id=company.id, name='Assets', nature='Asset', is_system=True)
    liability = AccountGroup(company_id=company.id, name='Liabilities', nature='Liability', is_system=True)
    income = AccountGroup(company_id=company.id, name='Income', nature='Income', is_system=True)
    expense = AccountGroup(company_id=company.id, name='Expenses', nature='Expense', is_system=True)
    db.session.add_all([asset, liability, income, expense])
    db.session.flush()

    current_assets = AccountGroup(company_id=company.id, name='Current Assets', parent_id=asset.id, nature='Asset')
    current_liabilities = AccountGroup(company_id=company.id, name='Current Liabilities', parent_id=liability.id, nature='Liability')
    sales_group = AccountGroup(company_id=company.id, name='Sales Accounts', parent_id=income.id, nature='Income')
    purchase_group = AccountGroup(company_id=company.id, name='Purchase Accounts', parent_id=expense.id, nature='Expense')
    db.session.add_all([current_assets, current_liabilities, sales_group, purchase_group])
    db.session.flush()

    debtors = AccountGroup(company_id=company.id, name='Sundry Debtors', parent_id=current_assets.id, nature='Asset')
    creditors = AccountGroup(company_id=company.id, name='Sundry Creditors', parent_id=current_liabilities.id, nature='Liability')
    bank_accounts = AccountGroup(company_id=company.id, name='Bank Accounts', parent_id=current_assets.id, nature='Asset')
    cash_group = AccountGroup(company_id=company.id, name='Cash-in-Hand', parent_id=current_assets.id, nature='Asset')
    taxes = AccountGroup(company_id=company.id, name='Duties & Taxes', parent_id=current_liabilities.id, nature='Liability')
    db.session.add_all([debtors, creditors, bank_accounts, cash_group, taxes])
    db.session.flush()

    ledgers = [
        Ledger(company_id=company.id, group_id=cash_group.id, name='Cash', is_system=True),
        Ledger(company_id=company.id, group_id=bank_accounts.id, name='Bank'),
        Ledger(company_id=company.id, group_id=sales_group.id, name='Sales Account'),
        Ledger(company_id=company.id, group_id=purchase_group.id, name='Purchase Account'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Output CGST'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Output SGST'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Output IGST'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Input CGST'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Input SGST'),
        Ledger(company_id=company.id, group_id=taxes.id, name='Input IGST'),
        Ledger(company_id=company.id, group_id=current_liabilities.id, name='Round Off'),
    ]
    db.session.add_all(ledgers)
    db.session.add_all([
        TaxRate(company_id=company.id, name=f'GST {rate}%', rate=Decimal(str(rate)),
                cgst_rate=Decimal(str(rate / 2)), sgst_rate=Decimal(str(rate / 2)),
                igst_rate=Decimal(str(rate)))
        for rate in (5, 12, 18, 28)
    ])
    db.session.add_all([
        Unit(company_id=company.id, name='Numbers', symbol='NOS', decimal_places=0),
        Unit(company_id=company.id, name='Pieces', symbol='PCS', decimal_places=0),
        Warehouse(company_id=company.id, name='Main Godown', is_default=True),
        StockGroup(company_id=company.id, name='General'),
    ])
    db.session.add_all([
        VoucherType(company_id=company.id, name=name, prefix=prefix, next_number=1, is_system=True)
        for name, prefix in (
            ('Sales', 'INV'), ('Purchase', 'PUR'), ('Payment', 'PAY'),
            ('Receipt', 'REC'), ('Contra', 'CNT'), ('Journal', 'JRN'),
        )
    ])
    db.session.commit()
    return company
