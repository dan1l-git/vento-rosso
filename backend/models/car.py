from database import db

class Car(db.Model):
    __tablename__ = 'cars'
    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(50), nullable=False)
    model_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    trims = db.relationship('Trim', backref='car', lazy=True, cascade="all, delete-orphan", order_by='Trim.sort_order')
    rules = db.relationship('CompatibilityRule', backref='car', lazy=True, cascade="all, delete-orphan")
    images = db.relationship('CarImage', backref='car', lazy=True, cascade="all, delete-orphan")

class Trim(db.Model):
    __tablename__ = 'trims'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    additional_cost = db.Column(db.Numeric(10, 2), default=0.00)
    sort_order = db.Column(db.Integer, default=0)

    options = db.relationship('TrimOption', backref='trim', lazy=True, cascade="all, delete-orphan")