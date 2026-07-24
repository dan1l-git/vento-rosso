import uuid
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from werkzeug.security import generate_password_hash

from app import socketio
from database import db
from models import OrderOption, User
from repositories.order_repository import OrderRepository
from repositories.user_repository import UserRepository
from repositories.exceptions import RepositoryError
from services.price_calculator import PriceCalculator
from utils.decorators import admin_required
from tasks import (
    generate_contract_pdf_task,
    send_order_status_notification,
    send_pdf_to_telegram_task,
    send_pdf_via_email_task
)

# New Blueprint for the Orders resource
orders_bp = Blueprint('orders', __name__)
order_repo = OrderRepository()
user_repo = UserRepository()

# Public order endpoints
@orders_bp.route('', methods=['POST'])
def create_order():
    """Create a new car configuration order (supports guest checkout)"""
    data = request.get_json()

    car_id = data.get('car_id')
    trim_id = data.get('trim_id')
    selected_options = data.get('selected_options', [])
    customer_data = data.get('customer')

    if not car_id or not trim_id or not customer_data:
        return jsonify({"error": "Missing required order data"}), 400

    # Secure server-side price recalculation (protection against frontend manipulation)
    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)
    if not price_data:
        return jsonify({"error": "Invalid configuration"}), 400

    # Find or create user via repository (Guest Checkout)
    user = user_repo.get_by_email(customer_data.get('email'))

    if not user:
        try:
            random_pwd = str(uuid.uuid4())
            user = user_repo.create(
                email=customer_data['email'],
                password_hash=generate_password_hash(random_pwd),
                first_name=customer_data.get('first_name', ''),
                last_name=customer_data.get('last_name', ''),
                phone=customer_data.get('phone', ''),
                role='CLIENT'
            )
        except RepositoryError as e:
            return jsonify({"error": "Could not create guest user", "details": str(e)}), 400

    try:
        # Create order record using repository
        new_order = order_repo.create(
            user_id=user.id,
            trim_id=trim_id,
            total_price=price_data['total_price']
        )

        # Save configuration history (options breakdown)
        for opt_data in price_data['options_breakdown']:
            order_opt = OrderOption(
                order_id=new_order.id,
                option_id=opt_data['id'],
                fixed_price=opt_data['price']
            )
            db.session.add(order_opt)

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Order created successfully",
            "order_id": new_order.id
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Could not create order", "details": str(e)}), 400


@orders_bp.route('', methods=['GET'])
@jwt_required()
def get_user_orders():
    """Get orders history for the currently logged-in client"""
    current_user_id = get_jwt_identity()
    orders = order_repo.get_user_orders(current_user_id)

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

# Protected endpoints
@orders_bp.route('/admin/all', methods=['GET'])
@admin_required()
def get_all_orders():
    """Fetch all system orders for admin panel (newest to oldest)"""
    orders = order_repo.get_all_orders_with_relations()

    result = []
    for order in orders:
        user_email = order.user.email if order.user else "Unknown Client"

        car_name = "Custom Configuration"
        if order.trim and order.trim.car:
            car_name = f"{order.trim.car.brand} {order.trim.car.model_name} ({order.trim.name})"

        selected_options_list = []
        for item in order.configured_options:
            if item.option:
                selected_options_list.append(f"{item.option.name} (${item.fixed_price})")

        result.append({
            "id": order.id,
            "user_email": user_email,
            "car_name": car_name,
            "options": selected_options_list,
            "total_price": float(order.total_price),
            "status": order.status.name if hasattr(order.status, 'name') else order.status,
            "created_at": order.created_at.strftime('%Y-%m-%d %H:%M')
        })

    return jsonify(result), 200


@orders_bp.route('/<int:order_id>/status', methods=['PATCH'])
@admin_required()
def update_order_status(order_id):
    """Update order status, broadcast via WebSockets, and trigger Celery tasks"""
    data = request.get_json()
    new_status = data.get('status')

    if not new_status:
        return jsonify({"error": "Status is required"}), 400

    order = order_repo.get_by_id(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    try:
        # Update status using repository
        order_repo.update(order, status=new_status)
    except RepositoryError as e:
        return jsonify({"error": "Could not update order status", "details": str(e)}), 400

    # Broadcast WebSocket message to all clients
    socketio.emit('order_status_update', {
        'order_id': order.id,
        'new_status': new_status
    })

    try:
        user_email = order.user.email if order.user else "Unknown Client"
        if order.user and order.user.first_name:
            client_name = f"{order.user.first_name} {order.user.last_name}".strip()
        else:
            client_name = user_email

        car_name = f"{order.trim.car.brand} {order.trim.car.model_name}" if order.trim and order.trim.car else "Custom Configuration"

        # 1. Send basic Telegram notification about status change
        send_order_status_notification.delay(
            order_id=order.id,
            status=new_status,
            client_name=client_name
        )

        # 2. If status is READY, trigger PDF generation workflow
        if new_status == 'READY':
            from celery import chain, group
            pdf_workflow = chain(
                generate_contract_pdf_task.s(
                    order_id=order.id,
                    client_name=client_name,
                    car_name=car_name,
                    total_price=float(order.total_price)
                ),
                group(
                    send_pdf_to_telegram_task.s(order.id),
                    send_pdf_via_email_task.s(order_id=order.id, client_email=user_email)
                )
            )
            pdf_workflow.apply_async()

    except Exception as e:
        print(f"Error dispatching Celery tasks for order {order.id}: {e}")

    return jsonify({"message": f"Order {order_id} updated successfully to {new_status}"}), 200