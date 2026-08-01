import os
from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from repositories.option_repository import OptionRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from flask_pydantic import validate
from schemas.option_schemas import CreateCategoryRequest, CreateOptionRequest

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Options and Categories resource
options_bp = Blueprint('options', __name__)

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Option categories managment
@options_bp.route('/categories', methods=['POST'])
@admin_required()
@validate(body=CreateCategoryRequest)
@inject
def create_category(body: CreateCategoryRequest, option_repo: OptionRepository = Provide[Container.option_repository]):
    """Create a new option category (e.g., Interior, Wheels, Paint)"""
    try:
        # Using BaseRepository create method since categories are managed via option_repo context
        new_category = option_repo.create_category(
            name=body.name,
            ui_type=body.ui_type
        )
        return jsonify({"message": "Category created", "category_id": new_category.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create category", "details": str(e)}), 400

# Options management (Admin with File Upload)
@options_bp.route('', methods=['POST'])
@admin_required()
@validate(form=CreateOptionRequest)
@inject
def create_option(form: CreateOptionRequest, option_repo: OptionRepository = Provide[Container.option_repository]):
    """Create a new configurable option, handling optional visual assets (images)"""
    visual_asset_url = None

    # Process uploaded visual file if present
    if 'file' in request.files:
        file = request.files['file']
        if file.filename != '':
            filename = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            visual_asset_url = f"/static/uploads/{filename}"

    try:
        new_option = option_repo.create(
            category_id=form.category_id,
            name=form.name,
            base_price=form.base_price,
            hex_code=form.hex_code,
            visual_asset_url=visual_asset_url
        )
        return jsonify({
            "message": "Option created",
            "option_id": new_option.id,
            "url": visual_asset_url
        }), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create option", "details": str(e)}), 400