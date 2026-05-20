import enum
from datetime import datetime

from sqlmodel import Field, SQLModel


class EmailCategory(str, enum.Enum):
    LEAD = "lead"
    SUPPORT = "support"
    MEETING_REQUEST = "meeting_request"
    INVOICE = "invoice"
    INTERNAL_TASK = "internal_task"
    LOW_PRIORITY = "low_priority"


class Classification(SQLModel, table=True):
    __tablename__ = "classifications"

    id: int | None = Field(default=None, primary_key=True)
    email_id: int = Field(foreign_key="emails.id", index=True)
    category: str = Field(description="EmailCategory value")
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
