import uuid
from datetime import datetime

from sqlalchemy.dialects.postgresql import UUID

from database import db

class UserSession(db.Model):
    __tablename__ = 'user_sessions'
    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    refresh_token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    user_agent = db.Column(db.String(255))
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_used_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    revoked_at = db.Column(db.DateTime, nullable=True)