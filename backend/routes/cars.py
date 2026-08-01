from flask import Blueprint, jsonify, request

from repositories.car_repository import CarRepository
from repositories.trim_repository import TrimRepository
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
def get_active_cars(car_repo: CarRepository = Provide[Container.car_repository]):
    """Get all active cars for the client catalog"""
    cars = car_repo.get_active_cars()
    result = []
    for car in cars:
        result.append({
            "id": car.id,
            "brand": car.brand,
            "model_name": car.model_name,
            "base_price": float(car.base_price)
        })
    return jsonify(result), 200


@cars_bp.route('/<int:car_id>', methods=['GET'])
@inject
def get_car_details(car_id, car_repo: CarRepository = Provide[Container.car_repository]):
    """Get detailed car configuration data including trims and options"""
    car = car_repo.get_car_with_trims(car_id, active_only=True)
    if not car:
        return jsonify({"error": "Car not found or inactive"}), 404

    trims_data = []
    for trim in car.trims:
        options_data = []
        for link in trim.options:
            opt = link.option
            final_price = link.override_price if link.override_price is not None else opt.base_price

            options_data.append({
                "id": opt.id,
                "category_id": opt.category_id,
                "name": opt.name,
                "price": float(final_price),
                "is_default": link.is_default,
                "hex_code": opt.hex_code,
                "visual_asset_url": opt.visual_asset_url
            })

        trims_data.append({
            "id": trim.id,
            "name": trim.name,
            "additional_cost": float(trim.additional_cost),
            "options": options_data
        })

    return jsonify({
        "id": car.id,
        "brand": car.brand,
        "model_name": car.model_name,
        "base_price": float(car.base_price),
        "trims": trims_data
    }), 200

# Protected endpoints
@cars_bp.route('/admin/all', methods=['GET'])
@admin_required()
@inject
def get_all_cars_admin(car_repo: CarRepository = Provide[Container.car_repository]):
    """Admin sees all cars, including inactive ones"""
    cars = car_repo.get_all()
    result = []
    for car in cars:
        result.append({
            "id": car.id,
            "brand": car.brand,
            "model_name": car.model_name,
            "base_price": float(car.base_price),
            "is_active": car.is_active
        })
    return jsonify(result), 200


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