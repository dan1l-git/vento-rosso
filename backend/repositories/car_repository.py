from models import Car
from sqlalchemy.orm import joinedload
from .base_repository import BaseRepository
from models import Option, Trim, TrimOption


class CarRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(Car, session)

    def get_active_cars(self):
        return (self.model.query
                .options(joinedload(Car.trims)
                    .joinedload(Trim.options)
                    .joinedload(TrimOption.option)
                    .joinedload(Option.category))
                .filter_by(is_active=True).all())

    def get_car_with_trims(self, car_id, active_only=True):
        query = self.model.query.options(joinedload(Car.trims))
        if active_only:
            query = query.filter_by(id=car_id, is_active=True)
        else:
            query = query.filter_by(id=car_id)
        return query.first()