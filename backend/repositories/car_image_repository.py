from models import CarImage
from .base_repository import BaseRepository

class CarImageRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(CarImage, session)

    def get_by_car(self, car_id):
        return CarImage.query.filter_by(car_id=car_id).order_by(CarImage.sort_order, CarImage.id).all()

    def get_cover_for_car(self, car_id):
        return CarImage.query.filter_by(car_id=car_id).order_by(CarImage.sort_order, CarImage.id).first()

    def get_by_car_and_option(self, car_id, option_id):
        return (CarImage.query
                .filter_by(car_id=car_id, option_id=option_id)
                .order_by(CarImage.sort_order, CarImage.id)
                .all())

    def get_by_trim(self, trim_id):
        return CarImage.query.filter_by(trim_id=trim_id).all()