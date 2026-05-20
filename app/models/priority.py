from datetime import datetime

from sqlmodel import Field, SQLModel


class PriorityScore(SQLModel, table=True):
    __tablename__ = "priority_scores"

    id: int | None = Field(default=None, primary_key=True)
    email_id: int = Field(foreign_key="emails.id", index=True)
    urgency: int = Field(ge=1, le=5, description="1=low, 5=critical")
    business_value: int = Field(ge=1, le=5, description="1=minimal, 5=high-revenue")
    priority_score: float = Field(description="urgency * business_value, range 1-25")
    factors: str = Field(default="{}", description="JSON-encoded scoring rationale")
    created_at: datetime = Field(default_factory=datetime.utcnow)
