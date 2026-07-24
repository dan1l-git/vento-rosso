from datetime import datetime

from database import db
from enums.order_status import OrderStatus

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trim_id = db.Column(db.Integer, db.ForeignKey('trims.id'), nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.PENDING)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    configured_options = db.relationship('OrderOption', backref='order', lazy=True, cascade="all, delete-orphan")
    trim = db.relationship('Trim')

class OrderOption(db.Model):
    __tablename__ = 'order_options'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    fixed_price = db.Column(db.Numeric(10, 2), nullable=False)

    option = db.relationship('Option')