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

    def get_active_cars(self):
        cars = self.car_repository.get_active_cars()
        return [
            {"id": c.id, "brand": c.brand, "model_name": c.model_name, "base_price": float(c.base_price)}
            for c in cars
        ]

    def get_car_details(self, car_id):
        car = self.car_repository.get_car_with_trims(car_id, active_only=True)
        if not car:
            raise CarNotFoundError(f"Car not found or inactive: {car_id}")

        trims_data = []
        for trim in car.trims:
            options_data = []
            for link in trim.options:
                opt = link.option
                final_price = link.override_price if link.override_price is not None else opt.base_price
                options_data.append({
                    "id": opt.id, "category_id": opt.category_id, "name": opt.name,
                    "price": float(final_price), "is_default": link.is_default,
                    "hex_code": opt.hex_code, "visual_asset_url": opt.visual_asset_url
                })
            trims_data.append({
                "id": trim.id, "name": trim.name,
                "additional_cost": float(trim.additional_cost), "options": options_data
            })

        return {
            "id": car.id, "brand": car.brand, "model_name": car.model_name,
            "base_price": float(car.base_price), "trims": trims_data
        }

    def get_all_cars_admin(self):
        cars = self.car_repository.get_all()
        return [
            {"id": c.id, "brand": c.brand, "model_name": c.model_name,
             "base_price": float(c.base_price), "is_active": c.is_active}
            for c in cars
        ]