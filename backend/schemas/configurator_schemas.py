from pydantic import BaseModel

class ValidateConfigurationRequest(BaseModel):
    car_id: int
    trim_id: int
    selected_options: list[int] = []