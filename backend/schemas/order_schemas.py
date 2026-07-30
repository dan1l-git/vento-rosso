from pydantic import BaseModel
from enums.order_status import OrderStatus

class UpdateOrderStatusRequest(BaseModel):
    status: OrderStatus

class CreateOrderRequest(BaseModel):
    car_id: int
    trim_id: int
    selected_options: list[int] = []