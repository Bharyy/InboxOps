import enum
from datetime import datetime

from sqlmodel import Field, SQLModel


class DraftStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    SENT = "sent"
    DISCARDED = "discarded"


class DraftReply(SQLModel, table=True):
    __tablename__ = "draft_replies"

    id: int | None = Field(default=None, primary_key=True)
    email_id: int = Field(foreign_key="emails.id", index=True)
    action_id: int | None = Field(default=None, foreign_key="actions.id")
    subject: str = Field(default="")
    body: str = Field(default="")
    tone: str = Field(default="professional")
    status: str = Field(default=DraftStatus.DRAFT.value)
    created_at: datetime = Field(default_factory=datetime.utcnow)
