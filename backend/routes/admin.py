import os

from celery import chain, group
from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

from app import socketio
from database import db
from models import Car, Option, OptionCategory, Order, OrderOption, Trim, TrimOption, User
from tasks import (
    generate_contract_pdf_task,
    send_order_status_notification,
    send_pdf_to_telegram_task,
    send_pdf_via_email_task
)
from utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__)

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Car Management (CARS)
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
    # Admin sees all cars, even inactive ones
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


# Trim Management (TRIMS)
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


# Option Category Management
@admin_bp.route('/categories', methods=['POST'])
@admin_required()
def create_category():
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({"error": "Missing required field: name"}), 400

    new_category = OptionCategory(name=data['name'], ui_type=data.get('ui_type', ''))
    db.session.add(new_category)
    db.session.commit()

    return jsonify({"message": "Category created", "category_id": new_category.id}), 201


# Option Management (WITH FILES)
@admin_bp.route('/options', methods=['POST'])
@admin_required()
def create_option():
    # Here we expect multipart/form-data, not JSON!
    category_id = request.form.get('category_id')
    name = request.form.get('name')
    base_price = request.form.get('base_price')
    hex_code = request.form.get('hex_code')  # can be empty

    if not category_id or not name or not base_price:
        return jsonify({"error": "Missing required fields: category_id, name, base_price"}), 400

    visual_asset_url = None

    # Process the uploaded file (if any)
    if 'file' in request.files:
        file = request.files['file']
        if file.filename != '':
            filename = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            # Generate the URL for the frontend to access the image
            visual_asset_url = f"/static/uploads/{filename}"

    new_option = Option(
        category_id=int(category_id),
        name=name,
        base_price=float(base_price),
        hex_code=hex_code,
        visual_asset_url=visual_asset_url
    )

    db.session.add(new_option)
    db.session.commit()

    return jsonify({"message": "Option created", "option_id": new_option.id, "url": visual_asset_url}), 201


# Linking options to trims (M:N)
@admin_bp.route('/trims/<int:trim_id>/options', methods=['POST'])
@admin_required()
def link_option_to_trim(trim_id):
    data = request.get_json()
    option_id = data.get('option_id')

    if not option_id:
        return jsonify({"error": "Missing option_id"}), 400

    # Check if this option is already linked to this trim
    existing_link = TrimOption.query.filter_by(trim_id=trim_id, option_id=option_id).first()
    if existing_link:
        return jsonify({"error": "This option is already linked to this trim"}), 409

    new_link = TrimOption(
        trim_id=trim_id,
        option_id=option_id,
        is_default=data.get('is_default', False),
        override_price=data.get('override_price')  # can be Null
    )

    db.session.add(new_link)
    db.session.commit()

    return jsonify({"message": "Option linked to trim successfully"}), 201


# User Management (Admin)
@admin_bp.route('/users', methods=['POST'])
@admin_required()
def create_user_direct():
    data = request.get_json()

    # Check for all required fields
    if not data or not data.get('email') or not data.get('password') or not data.get('role'):
        return jsonify({"error": "Missing required fields: email, password, role"}), 400

    # Check if email is already taken
    existing_user = User.query.filter_by(email=data['email']).first()
    if existing_user:
        return jsonify({"error": "User with this email already exists"}), 409

    # Securely hash the password before saving
    hashed_password = generate_password_hash(data['password'])

    # Create a new user
    new_user = User(
        email=data['email'],
        password_hash=hashed_password,
        role=data['role'].upper(),
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', '')
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "message": f"User {new_user.email} created successfully with role {new_user.role}",
        "user_id": new_user.id
    }), 201


@admin_bp.route('/orders', methods=['GET'])
@admin_required()
def get_all_orders():
    # Fetch all orders, sorting from newest to oldest
    orders = Order.query.order_by(Order.created_at.desc()).all()

    result = []
    for order in orders:
        # Safely fetch data (client might be deleted or is a guest)
        user_email = order.user.email if order.user else "Unknown Client"

        car_name = "Custom Configuration"
        if order.trim and order.trim.car:
            car_name = f"{order.trim.car.brand} {order.trim.car.model_name} ({order.trim.name})"

        order_options = OrderOption.query.filter_by(order_id=order.id).all()
        selected_options_list = []

        for item in order_options:
            if item.option:
                # Format string: "Option Name ($Price)"
                selected_options_list.append(f"{item.option.name} (${item.fixed_price})")

        result.append({
            "id": order.id,
            "user_email": user_email,
            "car_name": car_name,
            "options": selected_options_list,  # <--- New field for frontend
            "total_price": float(order.total_price),
            "status": order.status.name if hasattr(order.status, 'name') else order.status,
            "created_at": order.created_at.strftime('%Y-%m-%d %H:%M')
        })

    return jsonify(result), 200


@admin_bp.route('/orders/<int:order_id>/status', methods=['PATCH'])
@admin_required()
def update_order_status(order_id):
    data = request.get_json()
    new_status = data.get('status')

    if not new_status:
        return jsonify({"error": "Status is required"}), 400

    order = Order.query.get(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    # Update status and save to DB
    order.status = new_status
    db.session.commit()

    # Broadcast WebSocket message to all clients
    socketio.emit('order_status_update', {
        'order_id': order.id,
        'new_status': new_status
    })

    try:
        # Gather necessary data for tasks
        user_email = order.user.email if order.user else "Unknown Client"

        # Try to get the name, fallback to email
        if order.user and order.user.first_name:
            client_name = f"{order.user.first_name} {order.user.last_name}".strip()
        else:
            client_name = user_email

        car_name = f"{order.trim.car.brand} {order.trim.car.model_name}" if order.trim and order.trim.car else "Custom Configuration"

        # 1. ALWAYS send a basic Telegram notification about status change
        send_order_status_notification.delay(
            order_id=order.id,
            status=new_status,
            client_name=client_name
        )

        # 2. IF status is READY, trigger PDF generation and dispatch
        if new_status == 'READY':
            # Create a Workflow (chain): first generate PDF,
            # then process in parallel (via group) sending to Telegram and Email.
            # The file path (pdf_filepath) is automatically passed from the first task to the next two!
            pdf_workflow = chain(
                generate_contract_pdf_task.s(
                    order_id=order.id,
                    client_name=client_name,
                    car_name=car_name,
                    total_price=float(order.total_price)
                ),
                group(
                    send_pdf_to_telegram_task.s(order_id=order.id),
                    send_pdf_via_email_task.s(order_id=order.id, client_email=user_email)
                )
            )

            pdf_workflow.apply_async()

    except Exception as e:
        # Log the error so the client request doesn't fail if Redis is down
        print(f"Error dispatching Celery tasks for order {order.id}: {e}")

    return jsonify({"message": f"Order {order_id} updated successfully to {new_status}"}), 200