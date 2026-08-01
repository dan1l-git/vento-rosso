from models import Order, OrderOption, Trim
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from .exceptions import RepositoryError
from .base_repository import BaseRepository

class OrderRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(Order, session)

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

    def create_with_options(self, user_id, trim_id, total_price, options_breakdown):
        try:
            order = Order(
                user_id=user_id,
                trim_id=trim_id,
                total_price=total_price
            )
            self.session.add(order)
            self.session.flush()  # присвоює order.id, транзакція ще не завершена

            for opt_data in options_breakdown:
                order_option = OrderOption(
                    order_id=order.id,
                    option_id=opt_data['id'],
                    fixed_price=opt_data['price']
                )
                self.session.add(order_option)

            self.session.commit()
            return order
        except SQLAlchemyError as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to create order with options: {str(e)}")
