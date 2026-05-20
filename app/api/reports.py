from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlmodel import Session, select

from app.api.deps import get_db
from app.models.email import Email, EmailStatus
from app.schemas.report import BatchReport, EmailReport
from app.services.reporter import ReporterService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/email/{email_id}", response_model=EmailReport)
def get_email_report(email_id: int, session: Session = Depends(get_db)):
    email = session.get(Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    if email.status != EmailStatus.PROCESSED.value:
        raise HTTPException(status_code=409, detail="Email not yet processed")

    reporter = ReporterService(session)
    return reporter.build_email_report(email_id)


@router.get("/email/{email_id}/markdown", response_class=PlainTextResponse)
def get_email_report_markdown(email_id: int, session: Session = Depends(get_db)):
    email = session.get(Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")

    reporter = ReporterService(session)
    report = reporter.build_email_report(email_id)
    return reporter.to_markdown(report)


@router.get("/batch", response_model=BatchReport)
def get_batch_report(limit: int = 50, session: Session = Depends(get_db)):
    emails = session.exec(
        select(Email)
        .where(Email.status == EmailStatus.PROCESSED.value)
        .order_by(Email.processed_at.desc())
        .limit(limit)
    ).all()

    reporter = ReporterService(session)
    return reporter.build_batch_report([e.id for e in emails])
