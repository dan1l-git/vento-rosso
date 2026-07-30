from pydantic import BaseModel

class CreateCarRequest(BaseModel):
    brand: str
    model_name: str
    base_price: float
    is_active: bool = True

class CreateTrimRequest(BaseModel):
    name: str
    additional_cost: float = 0.00

class LinkOptionToTrimRequest(BaseModel):
    option_id: int
    is_default: bool = False
    override_price: float | None = None