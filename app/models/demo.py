from datetime import datetime

from app.extensions import db


class DemoWorkspace(db.Model):
    __tablename__ = 'demo_workspaces'

    license_id = db.Column(db.Integer, primary_key=True)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
