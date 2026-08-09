from datetime import datetime, timezone

from database import db
from enums.car_image_angle import CarImageAngle

class CarImage(db.Model):
    __tablename__ = 'car_images'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False, index=True)
    trim_id = db.Column(db.Integer, db.ForeignKey('trims.id'), nullable=True)
    option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=True)
    angle = db.Column(db.Enum(CarImageAngle), nullable=False)
    image_data = db.Column(db.LargeBinary, nullable=False)
    mime_type = db.Column(db.String(50), nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    trim = db.relationship('Trim')
    option = db.relationship('Option')
