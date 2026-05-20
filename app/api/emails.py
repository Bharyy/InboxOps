import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.agents.pipeline import EmailPipeline
from app.api.deps import get_db
from app.core.logging import get_logger
from app.models.email import Email, EmailStatus
from app.schemas.email import EmailIngest, EmailProcessResult, EmailResponse

logger = get_logger(__name__)
router = APIRouter(prefix="/emails", tags=["emails"])


@router.post("/ingest", response_model=EmailResponse, status_code=201)
def ingest_email(payload: EmailIngest, session: Session = Depends(get_db)):
    existing = session.exec(
        select(Email).where(Email.message_id == payload.message_id)
    ).first()
    if existing:
        return existing

    email = Email(
        message_id=payload.message_id,
        thread_id=payload.thread_id,
        subject=payload.subject,
        sender=payload.sender,
        recipients=payload.recipients,
        body_text=payload.body_text,
        body_html=payload.body_html,
        raw_headers=json.dumps(payload.raw_headers or {}),
        received_at=payload.received_at,
    )
    session.add(email)
    session.commit()
    session.refresh(email)

    logger.info("email_ingested", email_id=email.id, message_id=email.message_id)
    return email


@router.post("/{email_id}/process", response_model=EmailProcessResult)
def process_email(email_id: int, session: Session = Depends(get_db)):
    email = session.get(Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    if email.status == EmailStatus.PROCESSED.value:
        raise HTTPException(status_code=409, detail="Email already processed")

    pipeline = EmailPipeline(session)
    return pipeline.process(email)


@router.get("/", response_model=list[EmailResponse])
def list_emails(
    status: EmailStatus | None = None,
    limit: int = 50,
    offset: int = 0,
    session: Session = Depends(get_db),
):
    query = select(Email).offset(offset).limit(limit).order_by(Email.ingested_at.desc())
    if status:
        query = query.where(Email.status == status)
    return session.exec(query).all()


@router.get("/{email_id}", response_model=EmailResponse)
def get_email(email_id: int, session: Session = Depends(get_db)):
    email = session.get(Email, email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email
