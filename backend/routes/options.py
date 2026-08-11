import os
from flask import Blueprint, jsonify, request

from services.domain.option_service import OptionService
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from flask_pydantic import validate

from dependency_injector.wiring import inject, Provide
from containers import Container

from schemas.option_schemas import (
    CreateCategoryRequest, CreateOptionRequest,
    UpdateCategoryRequest, UpdateOptionRequest, ReorderOptionsRequest,
)
from services.domain.option_exceptions import (
    OptionNotFoundError, OptionInUseError, CategoryNotFoundError, CategoryInUseError,
)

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

@options_bp.route('/categories/<int:category_id>', methods=['PATCH'])
@admin_required()
@validate(body=UpdateCategoryRequest)
@inject
def update_category(category_id, body: UpdateCategoryRequest, option_service: OptionService = Provide[Container.option_service]):
    try:
        option_service.update_category(category_id, **body.model_dump(exclude_none=True))
        return jsonify({"message": "Category updated", "category_id": category_id}), 200
    except CategoryNotFoundError:
        return jsonify({"error": "Category not found"}), 404

@options_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_category(category_id, option_service: OptionService = Provide[Container.option_service]):
    try:
        option_service.delete_category(category_id)
        return jsonify({"message": "Category deleted"}), 200
    except CategoryNotFoundError:
        return jsonify({"error": "Category not found"}), 404
    except CategoryInUseError as e:
        return jsonify({"error": "Category still has options assigned", "details": str(e)}), 409

@options_bp.route('/<int:option_id>', methods=['PATCH'])
@admin_required()
@validate(form=UpdateOptionRequest)
@inject
def update_option(option_id, form: UpdateOptionRequest, option_service: OptionService = Provide[Container.option_service]):
    file = request.files.get('file')
    try:
        option_service.update_option(option_id, file=file, **form.model_dump(exclude_none=True))
        return jsonify({"message": "Option updated"}), 200
    except OptionNotFoundError:
        return jsonify({"error": "Option not found"}), 404

@options_bp.route('/<int:option_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_option(option_id, option_service: OptionService = Provide[Container.option_service]):
    try:
        option_service.delete_option(option_id)
        return jsonify({"message": "Option deleted"}), 200
    except OptionNotFoundError:
        return jsonify({"error": "Option not found"}), 404
    except OptionInUseError as e:
        return jsonify({"error": "Option is used in existing orders", "details": str(e)}), 409

@options_bp.route('/reorder', methods=['PATCH'])
@admin_required()
@validate(body=ReorderOptionsRequest)
@inject
def reorder_options(body: ReorderOptionsRequest, option_service: OptionService = Provide[Container.option_service]):
    option_service.reorder_options(body.order)
    return jsonify({"message": "Options reordered"}), 200