from repositories.order_repository import OrderRepository
from repositories.user_repository import UserRepository
from services.price_calculator import PriceCalculator
from services.analytics_service import AnalyticsService
from services.domain.order_exceptions import InvalidConfigurationError, OrderNotFoundError, UserNotFoundError

from enums.order_status import OrderStatus


class OrderService:
    def __init__(
            self,
            order_repository: OrderRepository,
            user_repository: UserRepository,
            socketio,
            notify_task,
            pdf_task,
            telegram_task,
            email_task
    ):
        self.order_repository = order_repository
        self.user_repository = user_repository
        self.socketio = socketio
        self.notify_task = notify_task
        self.pdf_task = pdf_task
        self.telegram_task = telegram_task
        self.email_task = email_task

    def create_order(self, user_id, car_id, trim_id, selected_options):
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(f"User not found: {user_id}")

        price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)
        if price_data is None:
            raise InvalidConfigurationError(f"Invalid car/trim/options combination: car_id={car_id}, trim_id={trim_id}")

        return self.order_repository.create_with_options(
            user_id=user.id, trim_id=trim_id,
            total_price=price_data['total_price'], options_breakdown=price_data['options_breakdown']
        )

    def update_order_status(self, order_id, new_status):
        order = self.order_repository.get_by_id(order_id)
        if not order:
            raise OrderNotFoundError(f"Order not found: {order_id}")

        self.order_repository.update(order, status=new_status)

        # Broadcast WebSocket message to all clients
        self.socketio.emit('order_status_update', {
            'order_id': order.id,
            'new_status': new_status.value
        })

        # A completed order moves the revenue numbers — push a delta (not a
        # full refetch) so the Analytics dashboard can patch its KPI cards
        # and the last point of the revenue trend chart live.
        if new_status == OrderStatus.COMPLETED:
            financials = AnalyticsService.get_financial_summary()
            revenue_vs_target = AnalyticsService.get_revenue_vs_target()
            if 'message' not in financials and revenue_vs_target:
                self.socketio.emit('analytics_update', {
                    'financials': {
                        'total_revenue': financials['total_revenue'],
                        'average_check': financials['average_check'],
                        'total_completed_orders': financials['total_completed_orders'],
                    },
                    'revenue_vs_target': revenue_vs_target,
                    'latest_point': {
                        'month': revenue_vs_target['period'],
                        'revenue': revenue_vs_target['actual'],
                    },
                })

        try:
            user_email = order.user.email if order.user else "Unknown Client"
            if order.user and order.user.first_name:
                client_name = f"{order.user.first_name} {order.user.last_name}".strip()
            else:
                client_name = user_email

            car_name = f"{order.trim.car.brand} {order.trim.car.model_name}" if order.trim and order.trim.car else "Custom Configuration"

            # 1. Send basic Telegram notification about status change
            self.notify_task.delay(
                order_id=order.id,
                status=new_status.value,
                client_name=client_name
            )

            # 2. If status is READY, trigger PDF generation workflow
            if new_status == OrderStatus.READY:
                from celery import chain, group
                pdf_workflow = chain(
                    self.pdf_task.s(
                        order_id=order.id,
                        client_name=client_name,
                        car_name=car_name,
                        total_price=float(order.total_price)
                    ),
                    group(
                        self.telegram_task.s(order.id),
                        self.email_task.s(order_id=order.id, client_email=user_email)
                    )
                )
                pdf_workflow.apply_async()
        except Exception as e:
            print(f"Error dispatching Celery tasks for order {order.id}: {e}")

        return order

    def get_user_orders(self, user_id):
        orders = self.order_repository.get_user_orders(user_id)
        result = []
        for order in orders:
            car_name = "Unknown Car"
            if order.trim and order.trim.car:
                car_name = f"{order.trim.car.brand} {order.trim.car.model_name} ({order.trim.name})"
            result.append({
                "id": order.id, "car_name": car_name, "total_price": float(order.total_price),
                "status": order.status.name if hasattr(order.status, 'name') else order.status,
                "created_at": order.created_at.strftime('%Y-%m-%d %H:%M')
            })
        return result

    def get_all_orders(self):
        orders = self.order_repository.get_all_orders_with_relations()
        result = []
        for order in orders:
            user_email = order.user.email if order.user else "Unknown Client"
            car_name = "Custom Configuration"
            if order.trim and order.trim.car:
                car_name = f"{order.trim.car.brand} {order.trim.car.model_name} ({order.trim.name})"
            selected_options_list = [
                f"{item.option.name} (${item.fixed_price})"
                for item in order.configured_options if item.option
            ]
            result.append({
                "id": order.id, "user_email": user_email, "car_name": car_name,
                "options": selected_options_list, "total_price": float(order.total_price),
                "status": order.status.name if hasattr(order.status, 'name') else order.status,
                "created_at": order.created_at.strftime('%Y-%m-%d %H:%M')
            })
        return result