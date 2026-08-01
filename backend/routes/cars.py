from flask import Blueprint, jsonify, request

from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from services.domain.car_service import CarService
from services.domain.car_exceptions import CarNotFoundError, OptionAlreadyLinkedError

from flask_pydantic import validate
from schemas.car_schemas import CreateCarRequest, CreateTrimRequest, LinkOptionToTrimRequest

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
            body.is_active
        )
        return jsonify({"message": "Car created successfully", "car_id": new_car.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create car", "details": str(e)}), 400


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