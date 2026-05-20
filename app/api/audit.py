from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from app.api.deps import get_db
from app.models.audit import AuditLog

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/", response_model=list[dict])
def list_audit_logs(
    email_id: int | None = None,
    event: str | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    session: Session = Depends(get_db),
):
    query = select(AuditLog).offset(offset).limit(limit).order_by(AuditLog.timestamp.desc())
    if email_id:
        query = query.where(AuditLog.email_id == email_id)
    if event:
        query = query.where(AuditLog.event == event)

    logs = session.exec(query).all()
    return [
        {
            "id": log.id,
            "email_id": log.email_id,
            "action_id": log.action_id,
            "event": log.event,
            "detail": log.detail,
            "outcome": log.outcome,
            "error_message": log.error_message,
            "timestamp": log.timestamp.isoformat(),
        }
        for log in logs
    ]
