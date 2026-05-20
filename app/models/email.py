import enum
from datetime import datetime

from sqlmodel import Field, SQLModel


class EmailStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class Email(SQLModel, table=True):
    __tablename__ = "emails"

    id: int | None = Field(default=None, primary_key=True)
    message_id: str = Field(unique=True, index=True, description="Gmail message ID for idempotency")
    thread_id: str | None = Field(default=None)
    subject: str = Field(default="")
    sender: str = Field(index=True)
    recipients: str = Field(default="", description="Comma-separated list")
    body_text: str = Field(default="")
    body_html: str = Field(default="")
    raw_headers: str = Field(default="{}", description="JSON-encoded headers")
    received_at: datetime = Field(default_factory=datetime.utcnow)
    ingested_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: datetime | None = Field(default=None)
    status: str = Field(default=EmailStatus.PENDING.value)
