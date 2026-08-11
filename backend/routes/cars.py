from flask import Blueprint, jsonify, request, Response

from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from services.domain.car_service import CarService
from services.domain.car_exceptions import CarNotFoundError, OptionAlreadyLinkedError, OptionNotLinkedError, TrimHasOrdersError

from flask_pydantic import validate
from schemas.car_schemas import (
    CreateCarRequest, UpdateCarRequest, CreateTrimRequest,
    LinkOptionToTrimRequest, CreateCarImageRequest, UpdateCarImageRequest,
    UpdateTrimRequest, ReorderTrimsRequest,
)

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Cars resource
cars_bp = Blueprint('cars', __name__)

# Public endpoints
@cars_bp.route('', methods=['GET'])
@inject
def get_active_cars(car_service: CarService = Provide[Container.car_service]):
    return jsonify(car_service.get_active_cars()), 200

@cars_bp.route('/<int:car_id>', methods=['GET'])
@inject
def get_car_details(car_id, car_service: CarService = Provide[Container.car_service]):
    try:
        return jsonify(car_service.get_car_details(car_id)), 200
    except CarNotFoundError:
        return jsonify({"error": "Car not found or inactive"}), 404

# Protected endpoints
@cars_bp.route('/admin/all', methods=['GET'])
@admin_required()
@inject
def get_all_cars_admin(car_service: CarService = Provide[Container.car_service]):
    return jsonify(car_service.get_all_cars_admin()), 200

@cars_bp.route('/admin/<int:car_id>', methods=['GET'])
@admin_required()
@inject
def get_car_admin(car_id, car_service: CarService = Provide[Container.car_service]):
    """Same as GET /<car_id>, but ignores is_active — used by the edit window
    so drafts (not yet published) can still be opened for editing."""
    try:
        return jsonify(car_service.get_car_details_admin(car_id)), 200
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404

@cars_bp.route('', methods=['POST'])
@admin_required()
@validate(body=CreateCarRequest)
@inject
def create_car(body: CreateCarRequest, car_service: CarService = Provide[Container.car_service]):
    """Create a new car model"""
    try:
        new_car = car_service.create_car(
            body.brand,
            body.model_name,
            body.base_price,
            body.is_active,
            body.description
        )
        return jsonify({"message": "Car created successfully", "car_id": new_car.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create car", "details": str(e)}), 400

@cars_bp.route('/<int:car_id>', methods=['PATCH'])
@admin_required()
@validate(body=UpdateCarRequest)
@inject
def update_car(car_id, body: UpdateCarRequest, car_service: CarService = Provide[Container.car_service]):
    """Partial update of car basics + is_active — also doubles as the
    'publish' action from the edit window (body: {"is_active": true})."""
    try:
        car_service.update_car(car_id, **body.model_dump(exclude_none=True))
        return jsonify({"message": "Car updated"}), 200
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not update car", "details": str(e)}), 400

@cars_bp.route('/<int:car_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_car(car_id, car_service: CarService = Provide[Container.car_service]):
    """Permanently deletes a car (and its trims/options-links/images).
    Fails with 400 if any of its trims already has real orders against it."""
    try:
        car_service.delete_car(car_id)
        return jsonify({"message": "Car deleted"}), 200
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not delete car — it may have existing orders", "details": str(e)}), 400

@cars_bp.route('/<int:car_id>/trims', methods=['POST'])
@admin_required()
@validate(body=CreateTrimRequest)
@inject
def add_trim_to_car(car_id, body: CreateTrimRequest, car_service: CarService = Provide[Container.car_service]):
    """Add a new trim level to a specific car"""
    try:
        new_trim = car_service.add_trim_to_car(
            car_id,
            body.name,
            body.additional_cost
        )
        return jsonify({
            "message": f"Trim '{new_trim.name}' added to car id: {car_id}",
            "trim_id": new_trim.id
        }), 201
    except CarNotFoundError as e:
        return jsonify({"error": "Could not add trim to car", "details": str(e)}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not add trim", "details": str(e)}), 400

@cars_bp.route('/trims/<int:trim_id>/options', methods=['POST'])
@admin_required()
@validate(body=LinkOptionToTrimRequest)
@inject
def link_option_to_trim(trim_id, body: LinkOptionToTrimRequest, car_service: CarService = Provide[Container.car_service]):
    try:
        car_service.link_option_to_trim(
            trim_id,
            body.option_id,
            body.is_default,
            body.override_price
        )
        return jsonify({"message": f"Option #{body.option_id} linked to trim #{trim_id} successfully"}), 201
    except OptionAlreadyLinkedError as e:
        return jsonify({"error": f"Option #{body.option_id} already linked to trim #{trim_id}"}), 409
    except RepositoryError as e:
        return jsonify({"error": "Could not link option", "details": str(e)}), 400

@cars_bp.route('/trims/<int:trim_id>/options/<int:option_id>', methods=['DELETE'])
@admin_required()
@inject
def unlink_option_from_trim(trim_id, option_id, car_service: CarService = Provide[Container.car_service]):
    try:
        car_service.unlink_option_from_trim(trim_id, option_id)
        return jsonify({"message": f"Option #{option_id} unlinked from trim #{trim_id}"}), 200
    except OptionNotLinkedError:
        return jsonify({"error": "Option is not linked to this trim"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not unlink option", "details": str(e)}), 400

@cars_bp.route('/<int:car_id>/images', methods=['POST'])
@admin_required()
@validate(form=CreateCarImageRequest)
@inject
def upload_car_image(car_id, form: CreateCarImageRequest, car_service: CarService = Provide[Container.car_service]):
    file = request.files.get('file')
    if file is None or file.filename == '':
        return jsonify({"error": "file is required"}), 400
    try:
        image = car_service.add_car_image(
            car_id=car_id, trim_id=form.trim_id, option_id=form.option_id,
            angle=form.angle, file=file
        )
        return jsonify({"message": "Image uploaded", "image_id": image.id}), 201
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not upload image", "details": str(e)}), 400

# Public — same visibility level as GET '' / GET '/<car_id>' above. Not gated behind
# admin_required so a plain <img src="/api/cars/images/<id>"> works without a token.
@cars_bp.route('/images/<int:image_id>', methods=['GET'])
@inject
def get_car_image(image_id, car_service: CarService = Provide[Container.car_service]):
    image = car_service.get_car_image(image_id)
    if image is None:
        return jsonify({"error": "Image not found"}), 404
    return Response(image.image_data, mimetype=image.mime_type)

# Admin-only — reassign an already-uploaded photo to a different trim/color,
# or clear it back to "all trims" / "no color". Previously the only way to
# fix a mistagged photo was delete + re-upload.
@cars_bp.route('/images/<int:image_id>', methods=['PATCH'])
@admin_required()
@validate(body=UpdateCarImageRequest)
@inject
def update_car_image(image_id, body: UpdateCarImageRequest, car_service: CarService = Provide[Container.car_service]):
    updated = car_service.update_car_image(image_id, body.trim_id, body.option_id)
    if updated is None:
        return jsonify({"error": "Image not found"}), 404
    return jsonify({"message": "Image updated"}), 200

@cars_bp.route('/images/<int:image_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_car_image(image_id, car_service: CarService = Provide[Container.car_service]):
    deleted = car_service.delete_car_image(image_id)
    if not deleted:
        return jsonify({"error": "Image not found"}), 404
    return jsonify({"message": "Image deleted"}), 200

@cars_bp.route('/trims/<int:trim_id>', methods=['PATCH'])
@admin_required()
@validate(body=UpdateTrimRequest)
@inject
def update_trim(trim_id, body: UpdateTrimRequest, car_service: CarService = Provide[Container.car_service]):
    try:
        car_service.update_trim(trim_id, **body.model_dump(exclude_none=True))
        return jsonify({"message": "Trim updated"}), 200
    except CarNotFoundError:
        return jsonify({"error": "Trim not found"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not update trim", "details": str(e)}), 400

@cars_bp.route('/trims/<int:trim_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_trim(trim_id, car_service: CarService = Provide[Container.car_service]):
    try:
        car_service.delete_trim(trim_id)
        return jsonify({"message": "Trim deleted"}), 200
    except CarNotFoundError:
        return jsonify({"error": "Trim not found"}), 404
    except TrimHasOrdersError as e:
        return jsonify({"error": "Trim has existing orders and cannot be deleted", "details": str(e)}), 409

@cars_bp.route('/<int:car_id>/trims/reorder', methods=['PATCH'])
@admin_required()
@validate(body=ReorderTrimsRequest)
@inject
def reorder_trims(car_id, body: ReorderTrimsRequest, car_service: CarService = Provide[Container.car_service]):
    try:
        car_service.reorder_trims(car_id, body.order)
        return jsonify({"message": "Trim reordered"}), 200
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404