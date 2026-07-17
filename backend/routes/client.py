import uuid
from database import db
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Car, TrimOption, Option, User, Order, OrderOption

from services.rule_engine import RuleEngine
from services.price_calculator import PriceCalculator

from werkzeug.security import generate_password_hash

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

@client_bp.route('/orders', methods=['POST'])
def create_order():
    data = request.get_json()

    car_id = data.get('car_id')
    trim_id = data.get('trim_id')
    selected_options = data.get('selected_options', [])
    customer_data = data.get('customer')

    if not car_id or not trim_id or not customer_data:
        return jsonify({"error": "Missing required order data"}), 400

    # 1. Сек'юрний перерахунок ціни на сервері (захист від маніпуляцій на фронті)
    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)
    if not price_data:
        return jsonify({"error": "Invalid configuration"}), 400

    # 2. Пошук або створення користувача (Guest Checkout)
    user = User.query.filter_by(email=customer_data.get('email')).first()

    if not user:
        # Створюємо нового користувача, якщо email не знайдено
        # Генеруємо випадковий пароль, оскільки це гостьовий чекаут
        random_pwd = str(uuid.uuid4())
        user = User(
            email=customer_data['email'],
            password_hash=generate_password_hash(random_pwd),
            first_name=customer_data.get('first_name', ''),
            last_name=customer_data.get('last_name', ''),
            phone=customer_data.get('phone', ''),
            role='CLIENT'
        )
        db.session.add(user)
        db.session.flush()  # Робимо flush, щоб отримати user.id до коміту

    # 3. Створення запису замовлення
    new_order = Order(
        user_id=user.id,
        trim_id=trim_id,
        total_price=price_data['total_price']
        # status за замовчуванням буде PENDING згідно з моделлю
    )
    db.session.add(new_order)
    db.session.flush()

    # 4. Збереження історії конфігурації (опцій)
    # Зберігаємо фіксовану ціну на момент покупки (fixed_price)
    for opt_data in price_data['options_breakdown']:
        order_opt = OrderOption(
            order_id=new_order.id,
            option_id=opt_data['id'],
            fixed_price=opt_data['price']
        )
        db.session.add(order_opt)

    # 5. Фіксуємо транзакцію в БД
    db.session.commit()

    # TODO (Етап 6+): Тут додамо виклик Celery для PDF та Telegram:
    # generate_contract_and_notify.delay(new_order.id)

    return jsonify({
        "status": "success",
        "message": "Order created successfully",
        "order_id": new_order.id
    }), 201


@client_bp.route('/orders', methods=['GET'])
@jwt_required()
def get_user_orders():
    current_user_id = get_jwt_identity()

    orders = Order.query.filter_by(user_id=current_user_id).order_by(Order.created_at.desc()).all()

    result = []
    for order in orders:
        car_name = "Unknown Car"
        if order.trim and order.trim.car:
            car_name = f"{order.trim.car.brand} {order.trim.car.model_name} ({order.trim.name})"

        result.append({
            "id": order.id,
            "car_name": car_name,
            "total_price": float(order.total_price),
            "status": order.status.name if hasattr(order.status, 'name') else order.status,
            "created_at": order.created_at.strftime('%Y-%m-%d %H:%M')
        })

    return jsonify(result), 200