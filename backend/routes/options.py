import os
from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from repositories.option_repository import OptionRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

# New Blueprint for the Options and Categories resource
options_bp = Blueprint('options', __name__)
option_repo = OptionRepository()

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Option categories managment
@options_bp.route('/categories', methods=['POST'])
@admin_required()
def create_category():
    """Create a new option category (e.g., Interior, Wheels, Paint)"""
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({"error": "Missing required field: name"}), 400

    try:
        # Using BaseRepository create method since categories are managed via option_repo context
        new_category = option_repo.create_category(
            name=data['name'],
            ui_type=data.get('ui_type', '')
        )
        return jsonify({"message": "Category created", "category_id": new_category.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create category", "details": str(e)}), 400

# Options management (Admin with File Upload)
@options_bp.route('', methods=['POST'])
@admin_required()
def create_option():
    """Create a new configurable option, handling optional visual assets (images)"""
    # Expects multipart/form-data payload
    category_id = request.form.get('category_id')
    name = request.form.get('name')
    base_price = request.form.get('base_price')
    hex_code = request.form.get('hex_code')  # Optional for colors

    if not category_id or not name or not base_price:
        return jsonify({"error": "Missing required fields: category_id, name, base_price"}), 400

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
            category_id=int(category_id),
            name=name,
            base_price=float(base_price),
            hex_code=hex_code,
            visual_asset_url=visual_asset_url
        )
        return jsonify({
            "message": "Option created",
            "option_id": new_option.id,
            "url": visual_asset_url
        }), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create option", "details": str(e)}), 400