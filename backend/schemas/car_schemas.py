from pydantic import BaseModel

from enums.car_image_angle import CarImageAngle

class CreateCarRequest(BaseModel):
    brand: str
    model_name: str
    description: str | None = None
    base_price: float
    is_active: bool = True

class UpdateCarRequest(BaseModel):
    brand: str | None = None
    model_name: str | None = None
    description: str | None = None
    base_price: float | None = None
    is_active: bool | None = None

class CreateTrimRequest(BaseModel):
    name: str
    additional_cost: float = 0.00

class LinkOptionToTrimRequest(BaseModel):
    option_id: int
    is_default: bool = False
    override_price: float | None = None

class CreateCarImageRequest(BaseModel):
    angle: CarImageAngle
    trim_id: int | None = None
    option_id: int | None = None

class UpdateCarImageRequest(BaseModel):
    trim_id: int | None = None
    option_id: int | None = None

class UpdateTrimRequest(BaseModel):
    name: str | None = None
    additional_cost: float | None = None

class ReorderTrimsRequest(BaseModel):
    order: list[int] # trim ids in the desired display order