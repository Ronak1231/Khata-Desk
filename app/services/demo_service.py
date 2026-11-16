import secrets
from datetime import datetime, timedelta

from app.extensions import db
from app.models import (
    AccountGroup, AuditLog, BillAllocation, Company, CompanySettings,
    Customer, CustomerPrice, CustomField, CustomFieldValue, DemoWorkspace,
    FinancialYear, GSTConfig, Ledger, StockGroup, StockItem, StockTransaction,
    Supplier, TaxRate, Unit, User, UserRole, Voucher, VoucherLine, VoucherType,
    Warehouse,
)


DEMO_LIFETIME = timedelta(hours=24)


def create_demo_workspace():
    license_id = _new_demo_license_id()
    workspace = DemoWorkspace(
        license_id=license_id,
        expires_at=datetime.utcnow() + DEMO_LIFETIME,
    )
    db.session.add(workspace)
    db.session.flush()

    user = User(
        username=f'demo_{license_id}',
        email=f'demo+{license_id}@example.invalid',
        full_name='Demo Administrator',
        license_id=license_id,
        is_admin=True,
        is_active=True,
    )
    db.session.add(user)
    from app.services.seed_service import ensure_license_company
    ensure_license_company(license_id, 'Demo Workspace')
    db.session.commit()
    return workspace, user


def cleanup_expired_demo_workspaces(now=None):
    now = now or datetime.utcnow()
    expired = DemoWorkspace.query.filter(DemoWorkspace.expires_at <= now).all()
    for workspace in expired:
        license_id = workspace.license_id
        company = Company.query.filter_by(license_id=license_id).first()
        user_ids = [
            row[0] for row in db.session.query(User.id)
            .filter_by(license_id=license_id).all()
        ]
        if company:
            company_id = company.id
            voucher_ids = [
                row[0] for row in db.session.query(Voucher.id)
                .filter_by(company_id=company_id).all()
            ]
            customer_ids = [
                row[0] for row in db.session.query(Customer.id)
                .filter_by(company_id=company_id).all()
            ]

            if voucher_ids:
                db.session.query(VoucherLine).filter(
                    VoucherLine.voucher_id.in_(voucher_ids)
                ).delete(synchronize_session=False)
                db.session.query(BillAllocation).filter(
                    BillAllocation.voucher_id.in_(voucher_ids)
                ).delete(synchronize_session=False)
            db.session.query(StockTransaction).filter_by(
                company_id=company_id
            ).delete(synchronize_session=False)
            if customer_ids:
                db.session.query(CustomerPrice).filter(
                    CustomerPrice.customer_id.in_(customer_ids)
                ).delete(synchronize_session=False)

            db.session.query(Voucher).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Customer).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Supplier).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(CustomFieldValue).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(CustomField).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(StockItem).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Ledger).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(AccountGroup).filter_by(company_id=company_id).update(
                {AccountGroup.parent_id: None},
                synchronize_session=False,
            )
            db.session.query(AccountGroup).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(StockGroup).filter_by(company_id=company_id).update(
                {StockGroup.parent_id: None},
                synchronize_session=False,
            )
            db.session.query(StockGroup).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Unit).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Warehouse).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(VoucherType).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(TaxRate).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(GSTConfig).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(FinancialYear).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(CompanySettings).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(AuditLog).filter_by(company_id=company_id).delete(synchronize_session=False)
            db.session.query(Company).filter_by(id=company_id).delete(synchronize_session=False)

        if user_ids:
            db.session.query(UserRole).filter(UserRole.user_id.in_(user_ids)).delete(synchronize_session=False)
            db.session.query(AuditLog).filter(AuditLog.user_id.in_(user_ids)).delete(synchronize_session=False)
        db.session.query(User).filter_by(license_id=license_id).delete(synchronize_session=False)
        db.session.delete(workspace)
    if expired:
        db.session.commit()


def _new_demo_license_id():
    while True:
        license_id = secrets.randbelow(2_000_000_000) + 1
        username = f'demo_{license_id}'
        if (
            not DemoWorkspace.query.filter_by(license_id=license_id).first()
            and not Company.query.filter_by(license_id=license_id).first()
            and not User.query.filter_by(username=username).first()
        ):
            return license_id
