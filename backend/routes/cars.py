from flask import Blueprint, jsonify, request

from repositories.car_repository import CarRepository
from repositories.trim_repository import TrimRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

# New Blueprint for the Cars resource
cars_bp = Blueprint('cars', __name__)
car_repo = CarRepository()
trim_repo = TrimRepository()

# Public endpoints
@cars_bp.route('', methods=['GET'])
def get_active_cars():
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
def get_car_details(car_id):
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
def get_all_cars_admin():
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
def create_car():
    """Create a new car model"""
    data = request.get_json()

    if not data or not data.get('brand') or not data.get('model_name') or not data.get('base_price'):
        return jsonify({"error": "Missing required fields: brand, model_name, base_price"}), 400

    try:
        new_car = car_repo.create(
            brand=data['brand'],
            model_name=data['model_name'],
            base_price=data['base_price'],
            is_active=data.get('is_active', True)
        )
        return jsonify({"message": "Car created successfully", "car_id": new_car.id}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create car", "details": str(e)}), 400


@cars_bp.route('/<int:car_id>/trims', methods=['POST'])
@admin_required()
def add_trim_to_car(car_id):
    """Add a new trim level to a specific car"""
    car = car_repo.get_by_id(car_id)
    if not car:
        return jsonify({"error": "Car not found"}), 404

    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({"error": "Missing required field: name"}), 400

    try:
        new_trim = trim_repo.create(
            car_id=car.id,
            name=data['name'],
            additional_cost=data.get('additional_cost', 0.00)
        )
        return jsonify({
            "message": f"Trim '{new_trim.name}' added to {car.brand} {car.model_name}",
            "trim_id": new_trim.id
        }), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not add trim", "details": str(e)}), 400

@cars_bp.route('/trims/<int:trim_id>/options', methods=['POST'])
@admin_required()
def link_option_to_trim(trim_id):
    data = request.get_json()
    option_id = data.get('option_id')
    if not option_id:
        return jsonify({"error": "Missing option_id"}), 400
    if trim_repo.check_option_linked(trim_id, option_id):
        return jsonify({"error": "This option is already linked to this trim"}), 409
    trim_repo.link_option(trim_id, option_id, data.get('is_default', False), data.get('override_price'))
    return jsonify({"message": "Option linked to trim successfully"}), 201