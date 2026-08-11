from pydantic import BaseModel

class CreateCategoryRequest(BaseModel):
    name: str
    ui_type: str = ''

class UpdateCategoryRequest(BaseModel):
    name: str | None = None
    ui_type: str | None = None

class CreateOptionRequest(BaseModel):
    category_id: int
    name: str
    base_price: float
    hex_code: str | None = None

class UpdateOptionRequest(BaseModel):
    name: str | None = None
    base_price: float | None = None
    hex_code: str | None = None

class ReorderOptionsRequest(BaseModel):
    order: list[int]  # option ids in the desired display order