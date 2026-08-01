from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from repositories.order_repository import OrderRepository
from repositories.user_repository import UserRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from flask_pydantic import validate
from schemas.order_schemas import UpdateOrderStatusRequest, CreateOrderRequest
from services.domain.order_service import OrderService
from services.domain.order_exceptions import InvalidConfigurationError, OrderNotFoundError

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Orders resource
orders_bp = Blueprint('orders', __name__)

# Public order endpoints
@orders_bp.route('', methods=['POST'])
@jwt_required()
@validate(body=CreateOrderRequest)
@inject
def create_order(
        body: CreateOrderRequest,
        user_repo: UserRepository = Provide[Container.user_repository],
        order_service: OrderService = Provide[Container.order_service]
):
    """Create a new car configuration order for the authenticated user"""
    current_user_id = get_jwt_identity()
    user = user_repo.get_by_id(current_user_id)

    try:
        new_order = order_service.create_order(
            user.id,
            body.car_id,
            body.trim_id,
            body.selected_options
        )
        return jsonify({
            "status": "success",
            "message": "Order created successfully",
            "order_id": new_order.id
        }), 201
    except InvalidConfigurationError as e:
        return jsonify({"error": str(e)}), 400
    except RepositoryError as e:
        return jsonify({"error": "Could not create order", "details": str(e)}), 400

@orders_bp.route('', methods=['GET'])
@jwt_required()
@inject
def get_user_orders(order_repo: OrderRepository = Provide[Container.order_repository]):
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
@inject
def get_all_orders(order_repo: OrderRepository = Provide[Container.order_repository]):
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
@validate(body=UpdateOrderStatusRequest)
@inject
def update_order_status(
        order_id,
        body: UpdateOrderStatusRequest,
        order_service: OrderService = Provide[Container.order_service]
):
    """Update order status, broadcast via WebSockets, and trigger Celery tasks"""
    try:
        order_service.update_order_status(order_id, body.status)
        return jsonify({"message": f"Order {order_id} updated successfully to {body.status.value}"}), 200
    except OrderNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not update order status", "details": str(e)}), 400