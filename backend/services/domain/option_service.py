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