from pydantic import BaseModel, Field


class PriorityResult(BaseModel):
    urgency: int = Field(ge=1, le=5)
    business_value: int = Field(ge=1, le=5)
    priority_score: float
    factors: dict


class PriorityResponse(BaseModel):
    id: int
    email_id: int
    urgency: int
    business_value: int
    priority_score: float

    model_config = {"from_attributes": True}
