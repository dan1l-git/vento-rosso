import enum
import uuid
from datetime import datetime
from database import db
from sqlalchemy.dialects.postgresql import UUID


# ==========================================
# ENUMS (Довідники для статусів та правил)
# ==========================================
class OrderStatus(enum.Enum):
    PENDING = "PENDING"
    IN_PRODUCTION = "IN_PRODUCTION"
    READY = "READY"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class RuleType(enum.Enum):
    REQUIRES = "REQUIRES"
    EXCLUDES = "EXCLUDES"


# ==========================================
# КОРИСТУВАЧІ ТА АНАЛІТИКА
# ==========================================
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
    sessions = db.relationship('VisitorSession', backref='user', lazy=True)


class VisitorSession(db.Model):
    __tablename__ = 'visitor_sessions'
    session_id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)


# ==========================================
# ГОЛОВНА ІЄРАРХІЯ (Каталог)
# ==========================================
class Car(db.Model):
    __tablename__ = 'cars'
    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(50), nullable=False)
    model_name = db.Column(db.String(100), nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    trims = db.relationship('Trim', backref='car', lazy=True, cascade="all, delete-orphan")
    rules = db.relationship('CompatibilityRule', backref='car', lazy=True, cascade="all, delete-orphan")


class Trim(db.Model):
    __tablename__ = 'trims'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    additional_cost = db.Column(db.Numeric(10, 2), default=0.00)

    options = db.relationship('TrimOption', backref='trim', lazy=True, cascade="all, delete-orphan")


# ==========================================
# СИСТЕМА ОПЦІЙ ТА ГНУЧКЕ ЦІНОУТВОРЕННЯ
# ==========================================
class OptionCategory(db.Model):
    __tablename__ = 'option_categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    ui_type = db.Column(db.String(50))

    options = db.relationship('Option', backref='category', lazy=True)


class Option(db.Model):
    __tablename__ = 'options'
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('option_categories.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    visual_asset_url = db.Column(db.String(255), nullable=True)
    hex_code = db.Column(db.String(10), nullable=True)


class TrimOption(db.Model):
    __tablename__ = 'trim_options'
    id = db.Column(db.Integer, primary_key=True)
    trim_id = db.Column(db.Integer, db.ForeignKey('trims.id'), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    is_default = db.Column(db.Boolean, default=False)
    override_price = db.Column(db.Numeric(10, 2), nullable=True)

    option = db.relationship('Option')


# ==========================================
# RULE ENGINE
# ==========================================
class CompatibilityRule(db.Model):
    __tablename__ = 'compatibility_rules'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    trigger_option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    dependent_option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    rule_type = db.Column(db.Enum(RuleType), nullable=False)

    trigger_option = db.relationship('Option', foreign_keys=[trigger_option_id])
    dependent_option = db.relationship('Option', foreign_keys=[dependent_option_id])


# ==========================================
# ЗВ'ЯЗОК З БІЗНЕСОМ (Замовлення)
# ==========================================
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