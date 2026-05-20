import json

from sqlmodel import Session

from app.core.logging import get_logger
from app.models.audit import AuditLog

logger = get_logger(__name__)


class AuditService:
    def __init__(self, session: Session):
        self.session = session

    def log(
        self,
        event: str,
        email_id: int | None = None,
        action_id: int | None = None,
        detail: dict | None = None,
        outcome: str = "success",
        error_message: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            email_id=email_id,
            action_id=action_id,
            event=event,
            detail=json.dumps(detail or {}),
            outcome=outcome,
            error_message=error_message,
        )
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)

        log_method = logger.error if outcome == "failure" else logger.info
        log_method("audit_logged", audit_event=event, email_id=email_id, outcome=outcome)

        return entry
