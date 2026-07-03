from flask import Blueprint, request, jsonify
from database import db
from models import Car, Trim
from utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__)

# Управління автомобілями (CARS)
@admin_bp.route('/cars', methods=['POST'])
@admin_required()
def create_car():
    data = request.get_json()

    if not data or not data.get('brand') or not data.get('model_name') or not data.get('base_price'):
        return jsonify({"error": "Missing required fields: brand, model_name, base_price"}), 400

    new_car = Car(
        brand=data['brand'],
        model_name=data['model_name'],
        base_price=data['base_price'],
        is_active=data.get('is_active', True)
    )

    db.session.add(new_car)
    db.session.commit()

    return jsonify({"message": "Car created successfully", "car_id": new_car.id}), 201


@admin_bp.route('/cars', methods=['GET'])
@admin_required()
def get_all_cars_admin():
    # Адмін бачить всі авто, навіть неактивні
    cars = Car.query.all()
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

# Управління комплектаціями (TRIMS)
@admin_bp.route('/cars/<int:car_id>/trims', methods=['POST'])
@admin_required()
def add_trim_to_car(car_id):
    car = Car.query.get(car_id)
    if not car:
        return jsonify({"error": "Car not found"}), 404

    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({"error": "Missing required field: name"}), 400

    new_trim = Trim(
        car_id=car.id,
        name=data['name'],
        additional_cost=data.get('additional_cost', 0.00)
    )

    db.session.add(new_trim)
    db.session.commit()

    return jsonify(
        {"message": f"Trim '{new_trim.name}' added to {car.brand} {car.model_name}", "trim_id": new_trim.id}), 201