from pydantic import BaseModel, Field

from app.models.classification import EmailCategory


class ClassificationResult(BaseModel):
    category: EmailCategory
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


class ClassificationResponse(BaseModel):
    id: int
    email_id: int
    category: EmailCategory
    confidence: float
    reasoning: str

    model_config = {"from_attributes": True}
