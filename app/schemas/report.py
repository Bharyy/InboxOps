from datetime import datetime

from pydantic import BaseModel


class EmailReport(BaseModel):
    email_id: int
    message_id: str
    subject: str
    sender: str
    received_at: datetime
    category: str
    confidence: float
    reasoning: str
    urgency: int
    business_value: int
    priority_score: float
    actions: list[dict]
    approval_needed: bool
    processed_at: datetime | None = None


class BatchReport(BaseModel):
    generated_at: datetime
    total_processed: int
    by_category: dict[str, int]
    by_priority: dict[str, int]
    pending_approvals: int
    emails: list[EmailReport]
