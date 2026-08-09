from pydantic import BaseModel, Field

class UpdateTargetRequest(BaseModel):
    monthly_target: float = Field(gt=0)
