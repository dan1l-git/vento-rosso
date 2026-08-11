import os
from werkzeug.utils import secure_filename

from repositories.option_repository import OptionRepository
from services.domain.option_exceptions import (
    OptionNotFoundError, OptionInUseError, CategoryNotFoundError, CategoryInUseError,
)

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class OptionService:
    def __init__(self, option_repository: OptionRepository):
        self.option_repository = option_repository

    def create_category(self, name, ui_type):
        return self.option_repository.create_category(name=name, ui_type=ui_type)

    def update_category(self, category_id, **fields):
        category = self.option_repository.get_category_by_id(category_id)
        if category is None:
            raise CategoryNotFoundError(f"No such category with id: {category_id}")
        return self.option_repository.update_category(category, **fields)

    def delete_category(self, category_id):
        category = self.option_repository.get_category_by_id(category_id)
        if category is None:
            raise CategoryNotFoundError(f"No such category with id: {category_id}")
        if category.options:
            raise CategoryInUseError(f"Category #{category_id} still has options assigned to it")
        self.option_repository.delete_category(category)

    def get_all_options(self):
        options = self.option_repository.get_all()
        return [
            {"id": o.id, "category_id": o.category_id, "name": o.name,
             "base_price": float(o.base_price), "hex_code": o.hex_code,
             "visual_asset_url": o.visual_asset_url}
            for o in options
        ]

    def get_all_categories(self):
        categories = self.option_repository.get_all_categories()
        return [{"id": c.id, "name": c.name, "ui_type": c.ui_type} for c in categories]

    def create_option(self, category_id, name, base_price, hex_code, file=None):
        visual_asset_url = None
        if file is not None and file.filename != '':
            filename = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            visual_asset_url = f"/static/uploads/{filename}"

        new_option = self.option_repository.create(
            category_id=category_id, name=name, base_price=base_price,
            hex_code=hex_code, visual_asset_url=visual_asset_url
        )
        return new_option, visual_asset_url

    def update_option(self, option_id, file=None, **fields):
        option = self.option_repository.get_by_id(option_id)
        if option is None:
            raise OptionNotFoundError(f"No such option with id: {option_id}")

        if file is not None and file.filename != '':
            # Replace the swatch photo — remove the old file from disk so
            # static/uploads doesn't accumulate files no admin can reach anymore.
            if option.visual_asset_url:
                old_path = os.path.join(UPLOAD_FOLDER, os.path.basename(option.visual_asset_url))
                if os.path.exists(old_path):
                    os.remove(old_path)
            filename = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            fields['visual_asset_url'] = f"/static/uploads/{filename}"

        return self.option_repository.update(option, **fields)

    def delete_option(self, option_id):
        option = self.option_repository.get_by_id(option_id)
        if option is None:
            raise OptionNotFoundError(f"No such option with id: {option_id}")
        if self.option_repository.is_in_orders(option_id):
            raise OptionInUseError(f"Option #{option_id} is used in existing orders and cannot be deleted")

        self.option_repository.unlink_from_all_trims(option_id)
        self.option_repository.delete_rules_referencing(option_id)
        self.option_repository.clear_from_images(option_id)
        self.option_repository.delete(option)

    def reorder_options(self, ordered_ids):
        self.option_repository.reorder(ordered_ids)