from datetime import datetime
import json

from app.extensions import db


class CustomField(db.Model):
    __tablename__ = 'custom_fields'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False, index=True)
    entity_type = db.Column(db.String(20), nullable=False)
    key = db.Column(db.String(64), nullable=False)
    label = db.Column(db.String(80), nullable=False)
    field_type = db.Column(db.String(16), nullable=False)
    options_json = db.Column(db.Text)
    include_in_pdf = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('company_id', 'entity_type', 'key', name='uq_custom_field_company_entity_key'),
    )

    @property
    def options(self):
        try:
            options = json.loads(self.options_json or '[]')
        except (TypeError, ValueError):
            return []
        return options if isinstance(options, list) else []


class CustomFieldValue(db.Model):
    __tablename__ = 'custom_field_values'

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False, index=True)
    field_id = db.Column(db.Integer, db.ForeignKey('custom_fields.id', ondelete='CASCADE'), nullable=False, index=True)
    entity_type = db.Column(db.String(20), nullable=False)
    record_id = db.Column(db.Integer, nullable=False, index=True)
    value = db.Column(db.String(500), nullable=False)

    field = db.relationship('CustomField')

    __table_args__ = (
        db.UniqueConstraint('field_id', 'record_id', name='uq_custom_field_value_record'),
    )
