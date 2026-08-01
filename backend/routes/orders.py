from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from repositories.order_repository import OrderRepository
from repositories.user_repository import UserRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from flask_pydantic import validate
from schemas.order_schemas import UpdateOrderStatusRequest, CreateOrderRequest
from services.domain.order_service import OrderService
from services.domain.order_exceptions import InvalidConfigurationError, OrderNotFoundError, UserNotFoundError

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Orders resource
orders_bp = Blueprint('orders', __name__)

# Public order endpoints
@orders_bp.route('', methods=['POST'])
@jwt_required()
@validate(body=CreateOrderRequest)
@inject
def create_order(body: CreateOrderRequest, order_service: OrderService = Provide[Container.order_service]):
    current_user_id = get_jwt_identity()
    try:
        new_order = order_service.create_order(current_user_id, body.car_id, body.trim_id, body.selected_options)
        return jsonify({"status": "success", "message": "Order created successfully", "order_id": new_order.id}), 201
    except UserNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except InvalidConfigurationError as e:
        return jsonify({"error": str(e)}), 400
    except RepositoryError as e:
        return jsonify({"error": "Could not create order", "details": str(e)}), 400

@orders_bp.route('', methods=['GET'])
@jwt_required()
@inject
def get_user_orders(order_service: OrderService = Provide[Container.order_service]):
    current_user_id = get_jwt_identity()
    return jsonify(order_service.get_user_orders(current_user_id)), 200

# Protected endpoints
@orders_bp.route('/admin/all', methods=['GET'])
@admin_required()
@inject
def get_all_orders(order_service: OrderService = Provide[Container.order_service]):
    return jsonify(order_service.get_all_orders()), 200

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