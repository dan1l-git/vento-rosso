from repositories.car_repository import CarRepository
from repositories.trim_repository import TrimRepository
from services.domain.car_exceptions import CarNotFoundError, OptionAlreadyLinkedError

class CarService:
    def __init__(self, car_repository: CarRepository, trim_repository: TrimRepository):
        self.car_repository = car_repository
        self.trim_repository = trim_repository

    def create_car(self, brand, model_name, base_price, is_active):
        return self.car_repository.create(
            brand=brand,
            model_name=model_name,
            base_price=base_price,
            is_active=is_active
        )

    def add_trim_to_car(self, car_id, name, additional_cost):
        if self.car_repository.get_by_id(car_id) is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")

        return self.trim_repository.create(
            car_id=car_id,
            name=name,
            additional_cost=additional_cost
        )

    def link_option_to_trim(self, trim_id, option_id, is_default, override_price):
        if self.trim_repository.check_option_linked(trim_id, option_id):
            raise OptionAlreadyLinkedError(f"Option #{option_id} already linked to trim with id: {trim_id}")

        return self.trim_repository.link_option(trim_id, option_id, is_default, override_price)