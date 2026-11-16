from flask_login import current_user
from app.models import Company


def current_company():
    if not current_user.is_authenticated or not current_user.license_id:
        return None
    return Company.query.filter_by(license_id=current_user.license_id).first()
