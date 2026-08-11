from repositories.car_repository import CarRepository
from repositories.trim_repository import TrimRepository
from repositories.car_image_repository import CarImageRepository
from repositories.exceptions import RepositoryError
from services.domain.car_exceptions import CarNotFoundError, OptionAlreadyLinkedError, OptionNotLinkedError, TrimHasOrdersError

class CarService:
    def __init__(self, car_repository: CarRepository, trim_repository: TrimRepository,
                 car_image_repository: CarImageRepository):
        self.car_repository = car_repository
        self.trim_repository = trim_repository
        self.car_image_repository = car_image_repository

    def create_car(self, brand, model_name, base_price, is_active, description=None):
        return self.car_repository.create(
            brand=brand,
            model_name=model_name,
            description=description,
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

    def unlink_option_from_trim(self, trim_id, option_id):
        link = self.trim_repository.check_option_linked(trim_id, option_id)
        if link is None:
            raise OptionNotLinkedError(f"Option #{option_id} is not linked to trim with id: {trim_id}")

        self.trim_repository.unlink_option(link)

    def get_active_cars(self):
        cars = self.car_repository.get_active_cars()
        result = []
        for c in cars:
            color_option_id = self._get_default_color_option_id(c.trims)
            images = (
                self.car_image_repository.get_by_car_and_option(c.id, color_option_id)
                if color_option_id else []
            )
            result.append({
                "id": c.id, "brand": c.brand, "model_name": c.model_name,
                "base_price": float(c.base_price), "description": c.description,
                "image_ids": [img.id for img in images],
                "engine": self._get_default_engine(c.trims),
            })
        return result

    def get_car_details(self, car_id):
        car = self.car_repository.get_car_with_trims(car_id, active_only=True)
        if not car:
            raise CarNotFoundError(f"Car not found or inactive: {car_id}")

        images = self.car_image_repository.get_by_car(car_id)
        return {
            "id": car.id, "brand": car.brand, "model_name": car.model_name,
            "description": car.description, "base_price": float(car.base_price),
            "trims": self._serialize_trims(car.trims),
            "images": self._serialize_images(images),
        }

    def get_car_details_admin(self, car_id):
        """Same as get_car_details, but ignores the is_active filter (drafts included)
        and adds is_active — used by the edit window."""
        car = self.car_repository.get_car_with_trims(car_id, active_only=False)
        if not car:
            raise CarNotFoundError(f"Car not found: {car_id}")

        images = self.car_image_repository.get_by_car(car_id)
        return {
            "id": car.id, "brand": car.brand, "model_name": car.model_name,
            "description": car.description, "base_price": float(car.base_price), "is_active": car.is_active,
            "trims": self._serialize_trims(car.trims),
            "images": self._serialize_images(images),
        }

    def _serialize_trims(self, trims):
        trims_data = []
        for trim in trims:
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
        return trims_data

    def get_all_cars_admin(self):
        cars = self.car_repository.get_all()
        result = []
        for c in cars:
            cover = self.car_image_repository.get_cover_for_car(c.id)
            result.append({
                "id": c.id, "brand": c.brand, "model_name": c.model_name,
                "base_price": float(c.base_price), "is_active": c.is_active,
                "cover_image_id": cover.id if cover else None,
            })
        return result

    def update_car(self, car_id, **fields):
        car = self.car_repository.get_by_id(car_id)
        if car is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")
        return self.car_repository.update(car, **fields)

    def delete_car(self, car_id):
        car = self.car_repository.get_by_id(car_id)
        if car is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")
        # Trims/rules/images cascade at the ORM level (Car model relationships).
        # If any trim already has real orders against it, the DB FK on
        # orders.trim_id (no ON DELETE cascade) rejects the delete and
        # BaseRepository.delete surfaces it as a RepositoryError.
        self.car_repository.delete(car)

    def add_car_image(self, car_id, trim_id, option_id, angle, file):
        car = self.car_repository.get_by_id(car_id)
        if car is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")

        return self.car_image_repository.create(
            car_id=car_id, trim_id=trim_id, option_id=option_id,
            angle=angle,
            image_data=file.read(),
            mime_type=file.mimetype or 'application/octet-stream',
        )

    def get_car_image(self, image_id):
        return self.car_image_repository.get_by_id(image_id)

    def update_car_image(self, image_id, trim_id, option_id):
        image = self.car_image_repository.get_by_id(image_id)
        if image is None:
            return None
        # Always set both fields (not exclude_none-style partial update) —
        # this is the only way the admin can clear a photo back to "all
        # trims" / "no color" after it was tagged, not just reassign it.
        return self.car_image_repository.update(image, trim_id=trim_id, option_id=option_id)

    def delete_car_image(self, image_id):
        image = self.car_image_repository.get_by_id(image_id)
        if image is None:
            return False
        self.car_image_repository.delete(image)
        return True

    def update_trim(self, trim_id, **fields):
        trim = self.trim_repository.get_by_id(trim_id)
        if trim is None:
            raise CarNotFoundError(f"No such trim with id: {trim_id}")
        return self.trim_repository.update(trim, **fields)

    def delete_trim(self, trim_id):
        trim = self.trim_repository.get_by_id(trim_id)
        if trim is None:
            raise CarNotFoundError(f"No such trim with id: {trim_id}")

        # car_images.trim_id has no ON DELETE cascade — fall photos tagged to this
        # trim back to "all trims" instead of forcing a manual reassign first.
        for image in self.car_image_repository.get_by_trim(trim_id):
            self.car_image_repository.update(image, trim_id=None, option_id=image.option_id)

        try:
            self.trim_repository.delete(trim)
        except RepositoryError as e:
            # orders.trim_id has no cascade — real orders against this trim block the delete
            raise TrimHasOrdersError(f"Trim #{trim_id} has existing orders and cannot be deleted") from e

    def reorder_trims(self, car_id, ordered_ids):
        if self.car_repository.get_by_id(car_id) is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")
        self.trim_repository.reorder(car_id, ordered_ids)

    @staticmethod
    def _get_default_engine(trims):
        if not trims:
            return None
        cheapest_trim = min(trims, key=lambda t: t.additional_cost)
        engine_link = next(
            (link for link in cheapest_trim.options
             if link.is_default and link.option.category.name == "Engine"),
            None
        )
        return engine_link.option.name if engine_link else None

    @staticmethod
    def _get_default_color_option_id(trims):
        if not trims:
            return None
        cheapest_trim = min(trims, key=lambda t: t.additional_cost)
        # Unlike engine, colors are never marked is_default through the admin
        # UI (CarEditor has no control for it, the API defaults it to False)
        # — so we match Configurator.tsx's own convention instead: the first
        # option in the trim that has a hex_code, is_default or not.
        color_link = next(
            (link for link in cheapest_trim.options if link.option.hex_code is not None),
            None
        )
        return color_link.option_id if color_link else None

    @staticmethod
    def _serialize_images(images):
        return [
            {"id": img.id, "angle": img.angle.value, "trim_id": img.trim_id, "option_id": img.option_id}
            for img in images
        ]