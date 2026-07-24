import uuid

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from werkzeug.security import generate_password_hash

from database import db
from models import Car, Option, Order, OrderOption, TrimOption, User
from services.price_calculator import PriceCalculator
from services.rule_engine import RuleEngine

client_bp = Blueprint('client', __name__)


# Get catalog (All active cars)
@client_bp.route('/cars', methods=['GET'])
def get_active_cars():
    # Clients only see active models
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


# Car details (For the configurator page)
@client_bp.route('/cars/<int:car_id>', methods=['GET'])
def get_car_details(car_id):
    car = Car.query.filter_by(id=car_id, is_active=True).first()
    if not car:
        return jsonify({"error": "Car not found or inactive"}), 404

    trims_data = []
    # Iterate through each trim of this car
    for trim in car.trims:
        # Find all options linked to this trim (from M:N table)
        trim_links = TrimOption.query.filter_by(trim_id=trim.id).all()
        options_data = []

        for link in trim_links:
            opt = Option.query.get(link.option_id)

            # Pricing logic: if override_price exists for this trim, use it, otherwise use base_price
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

    # Build a single hierarchical data structure for the frontend
    return jsonify({
        "id": car.id,
        "brand": car.brand,
        "model_name": car.model_name,
        "base_price": float(car.base_price),
        "trims": trims_data
    }), 200


# Configuration validation and calculation
@client_bp.route('/configurator/validate', methods=['POST'])
def validate_and_calculate():
    data = request.get_json()

    car_id = data.get('car_id')
    trim_id = data.get('trim_id')
    # If the user didn't select any options, use an empty list by default
    selected_options = data.get('selected_options', [])

    if not car_id or not trim_id:
        return jsonify({"error": "Missing required fields: car_id, trim_id"}), 400

    # Step 1: Check Rule Engine
    is_valid, errors = RuleEngine.validate_configuration(selected_options)

    if not is_valid:
        # If there are conflicts, return 400 status and a list of specific errors
        return jsonify({
            "status": "invalid",
            "errors": errors
        }), 400

    # Step 2: Check Price Calculator
    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)

    if not price_data:
        return jsonify({"error": "Invalid car_id or trim_id combination"}), 404

    # Step 3: Successful response with ready receipt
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

    # 1. Secure server-side price recalculation (protection against frontend manipulation)
    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)
    if not price_data:
        return jsonify({"error": "Invalid configuration"}), 400

    # 2. Find or create user (Guest Checkout)
    user = User.query.filter_by(email=customer_data.get('email')).first()

    if not user:
        # Create a new user if email is not found
        # Generate a random password since this is a guest checkout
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
        db.session.flush()  # Flush to get user.id before commit

    # 3. Create order record
    new_order = Order(
        user_id=user.id,
        trim_id=trim_id,
        total_price=price_data['total_price']
        # status will default to PENDING according to the model
    )
    db.session.add(new_order)
    db.session.flush()

    # 4. Save configuration history (options)
    # Save the fixed price at the time of purchase (fixed_price)
    for opt_data in price_data['options_breakdown']:
        order_opt = OrderOption(
            order_id=new_order.id,
            option_id=opt_data['id'],
            fixed_price=opt_data['price']
        )
        db.session.add(order_opt)

    # 5. Commit transaction to DB
    db.session.commit()

    # TODO (Stage 6+): Trigger Celery for PDF and Telegram here:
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