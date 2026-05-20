from datetime import datetime

from sqlmodel import Field, SQLModel


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    id: int | None = Field(default=None, primary_key=True)
    email_id: int | None = Field(default=None, foreign_key="emails.id", index=True)
    action_id: int | None = Field(default=None, foreign_key="actions.id")
    event: str = Field(description="e.g. email.ingested, email.classified, action.executed")
    detail: str = Field(default="{}", description="JSON event payload")
    outcome: str = Field(default="success", description="success, failure, skipped")
    error_message: str | None = Field(default=None)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
