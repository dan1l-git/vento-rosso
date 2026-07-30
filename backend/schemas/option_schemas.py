from pydantic import BaseModel

class CreateCategoryRequest(BaseModel):
    name: str
    ui_type: str = ''

class CreateOptionRequest(BaseModel):
    category_id: int
    name: str
    base_price: float
    hex_code: str | None = None