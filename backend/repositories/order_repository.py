from models import Order, OrderOption, Trim
from sqlalchemy.orm import joinedload
from .base_repository import BaseRepository

class OrderRepository(BaseRepository):
    def __init__(self):
        super().__init__(Order)

    def get_all_orders_with_relations(self):
        return self.model.query.options(
            joinedload(Order.user),
            joinedload(Order.trim).joinedload(Trim.car),
            joinedload(Order.configured_options).joinedload(OrderOption.option)
        ).order_by(Order.created_at.desc()).all()

    def get_user_orders(self, user_id):
        return self.model.query.filter_by(user_id=user_id).options(
            joinedload(Order.trim).joinedload(Trim.car)
        ).order_by(Order.created_at.desc()).all()