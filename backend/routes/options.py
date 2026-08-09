import os
from flask import Blueprint, jsonify, request

from services.domain.option_service import OptionService
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from flask_pydantic import validate
from schemas.option_schemas import CreateCategoryRequest, CreateOptionRequest

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Options and Categories resource
options_bp = Blueprint('options', __name__)

# Read endpoints — admin-only catalog for pickers (linking options to trims)
@options_bp.route('', methods=['GET'])
@admin_required()
@inject
def list_options(option_service: OptionService = Provide[Container.option_service]):
    return jsonify(option_service.get_all_options()), 200


@options_bp.route('/categories', methods=['GET'])
@admin_required()
@inject
def list_categories(option_service: OptionService = Provide[Container.option_service]):
    return jsonify(option_service.get_all_categories()), 200


# Option categories managment
@options_bp.route('/categories', methods=['POST'])
@admin_required()
@validate(body=CreateCategoryRequest)
@inject
def create_category(body: CreateCategoryRequest, option_service: OptionService = Provide[Container.option_service]):
    try:
        new_category = option_service.create_category(name=body.name, ui_type=body.ui_type)
        return jsonify({"message": "Category created", "category_id": new_category.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create category", "details": str(e)}), 400

# Options management (Admin with File Upload)
@options_bp.route('', methods=['POST'])
@admin_required()
@validate(form=CreateOptionRequest)
@inject
def create_option(form: CreateOptionRequest, option_service: OptionService = Provide[Container.option_service]):
    file = request.files.get('file')
    try:
        new_option, visual_asset_url = option_service.create_option(
            category_id=form.category_id, name=form.name, base_price=form.base_price,
            hex_code=form.hex_code, file=file
        )
        return jsonify({"message": "Option created", "option_id": new_option.id, "url": visual_asset_url}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create option", "details": str(e)}), 400