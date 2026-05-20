from datetime import datetime

from pydantic import BaseModel

from app.models.email import EmailStatus


class EmailIngest(BaseModel):
    """Payload for manually ingesting an email."""
    message_id: str
    thread_id: str | None = None
    subject: str = ""
    sender: str
    recipients: str = ""
    body_text: str = ""
    body_html: str = ""
    raw_headers: dict | None = None
    received_at: datetime | None = None


class EmailResponse(BaseModel):
    id: int
    message_id: str
    subject: str
    sender: str
    status: str
    received_at: datetime
    ingested_at: datetime
    processed_at: datetime | None = None

    model_config = {"from_attributes": True}


class EmailProcessResult(BaseModel):
    email_id: int
    message_id: str
    category: str
    confidence: float
    priority_score: float
    actions_planned: list[str]
    approval_required: bool
