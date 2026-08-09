import uuid
from datetime import datetime

from sqlalchemy.dialects.postgresql import UUID

from database import db

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="CLIENT")
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    orders = db.relationship('Order', backref='user', lazy=True)
    sessions = db.relationship('VisitorSession', backref='user', lazy=True, cascade="all, delete-orphan")
    auth_sessions = db.relationship('UserSession', backref='user', lazy=True, cascade="all, delete-orphan")

class VisitorSession(db.Model):
    __tablename__ = 'visitor_sessions'
    session_id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)