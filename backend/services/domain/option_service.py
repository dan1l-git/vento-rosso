import os
from werkzeug.utils import secure_filename

from repositories.option_repository import OptionRepository

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class OptionService:
    def __init__(self, option_repository: OptionRepository):
        self.option_repository = option_repository

    def create_category(self, name, ui_type):
        return self.option_repository.create_category(name=name, ui_type=ui_type)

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