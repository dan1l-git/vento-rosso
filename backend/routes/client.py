from flask import Blueprint, jsonify, request
from models import Car, TrimOption, Option

from services.rule_engine import RuleEngine
from services.price_calculator import PriceCalculator

client_bp = Blueprint('client', __name__)

# Отримання каталогу (Всі активні авто)
@client_bp.route('/cars', methods=['GET'])
def get_active_cars():
    # Клієнти бачать тільки активні моделі
    cars = Car.query.filter_by(is_active=True).all()
    result = []
    for car in cars:
        result.append({
            "id": car.id,
            "brand": car.brand,
            "model_name": car.model_name,
            "base_price": float(car.base_price)
        })
    return jsonify(result), 200

# Деталі авто (Для сторінки конфігуратора)
@client_bp.route('/cars/<int:car_id>', methods=['GET'])
def get_car_details(car_id):
    car = Car.query.filter_by(id=car_id, is_active=True).first()
    if not car:
        return jsonify({"error": "Car not found or inactive"}), 404

    trims_data = []
    # Проходимося по кожній комплектації цього авто
    for trim in car.trims:
        # Шукаємо всі опції, які прив'язані до цієї комплектації (з таблиці M:N)
        trim_links = TrimOption.query.filter_by(trim_id=trim.id).all()
        options_data = []

        for link in trim_links:
            opt = Option.query.get(link.option_id)

            # Логіка ціноутворення: якщо є override_price для цієї комплектації, беремо її, інакше base_price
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

    # Формуємо одну велику "пірамідку" даних для фронтенду
    return jsonify({
        "id": car.id,
        "brand": car.brand,
        "model_name": car.model_name,
        "base_price": float(car.base_price),
        "trims": trims_data
    }), 200

# Валідація та прорахунок конфігурації
@client_bp.route('/configurator/validate', methods=['POST'])
def validate_and_calculate():
    data = request.get_json()

    car_id = data.get('car_id')
    trim_id = data.get('trim_id')
    # Якщо користувач не вибрав жодної опції, беремо порожній список за замовчуванням
    selected_options = data.get('selected_options', [])

    if not car_id or not trim_id:
        return jsonify({"error": "Missing required fields: car_id, trim_id"}), 400

    # Крок 1: Перевірка Rule Engine
    is_valid, errors = RuleEngine.validate_configuration(selected_options)

    if not is_valid:
        # Якщо є конфлікти, повертаємо статус 400 і список конкретних помилок
        return jsonify({
            "status": "invalid",
            "errors": errors
        }), 400

    # Крок 2: Перевірка Price Calculator
    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)

    if not price_data:
        return jsonify({"error": "Invalid car_id or trim_id combination"}), 404

    # Крок 3: Успішна відповідь з готовим чеком
    return jsonify({
        "status": "valid",
        "message": "Configuration is valid and ready for checkout",
        "pricing": price_data
    }), 200