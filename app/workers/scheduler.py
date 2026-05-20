"""
Background scheduler for periodic tasks:
- Check pending follow-ups and approvals
- Sync new emails from Gmail
"""

from datetime import datetime, timedelta

from sqlmodel import Session, select

from app.agents.pipeline import EmailPipeline
from app.core.logging import get_logger
from app.db.engine import engine
from app.integrations.gmail import GmailAdapter
from app.models.action import Action, ActionStatus, ActionType
from app.models.email import Email, EmailStatus
from app.schemas.email import EmailIngest
from app.services.audit import AuditService

logger = get_logger(__name__)


def check_pending_approvals():
    """Log a warning for actions awaiting approval for more than 24 hours."""
    with Session(engine) as session:
        cutoff = datetime.utcnow() - timedelta(hours=24)
        stale = session.exec(
            select(Action).where(
                Action.status == ActionStatus.AWAITING_APPROVAL.value,
                Action.created_at < cutoff,
            )
        ).all()

        if stale:
            logger.warning("stale_approvals_found", count=len(stale))
            audit = AuditService(session)
            for action in stale:
                audit.log(
                    "approval.stale",
                    email_id=action.email_id,
                    action_id=action.id,
                    detail={"hours_pending": 24},
                    outcome="warning",
                )


def check_followups():
    """Find follow-up actions whose delay has elapsed and flag them."""
    import json

    with Session(engine) as session:
        followups = session.exec(
            select(Action).where(
                Action.action_type == ActionType.SCHEDULE_FOLLOWUP.value,
                Action.status == ActionStatus.EXECUTED.value,
            )
        ).all()

        now = datetime.utcnow()
        audit = AuditService(session)

        for action in followups:
            payload = json.loads(action.payload) if isinstance(action.payload, str) else action.payload
            delay_hours = payload.get("delay_hours", 48)
            due_at = action.executed_at + timedelta(hours=delay_hours) if action.executed_at else None

            if due_at and now >= due_at:
                logger.info("followup_due", email_id=action.email_id, action_id=action.id)
                audit.log(
                    "followup.due",
                    email_id=action.email_id,
                    action_id=action.id,
                    detail={"reason": payload.get("reason", ""), "delay_hours": delay_hours},
                )


def sync_gmail_inbox():
    """Pull unread emails from Gmail and ingest any we haven't seen."""
    try:
        gmail = GmailAdapter()
        messages = gmail.list_messages(query="is:unread", max_results=20)
    except Exception as e:
        logger.warning("gmail_sync_failed", error=str(e))
        return

    with Session(engine) as session:
        for msg in messages:
            message_id = msg.get("id") or msg.get("messageId", "")
            if not message_id:
                continue

            existing = session.exec(
                select(Email).where(Email.message_id == message_id)
            ).first()
            if existing:
                continue

            detail = gmail.get_message(message_id)
            email = Email(
                message_id=message_id,
                subject=detail.get("subject", ""),
                sender=detail.get("from", ""),
                recipients=detail.get("to", ""),
                body_text=detail.get("body", detail.get("text", "")),
                status=EmailStatus.PENDING.value,
            )
            session.add(email)
            session.commit()
            session.refresh(email)

            logger.info("gmail_email_synced", email_id=email.id, message_id=message_id)

            pipeline = EmailPipeline(session)
            try:
                pipeline.process(email)
            except Exception as e:
                logger.error("auto_process_failed", email_id=email.id, error=str(e))


def run_scheduler():
    """Start the background scheduler with APScheduler."""
    from apscheduler.schedulers.blocking import BlockingScheduler

    setup_logging_for_worker()

    scheduler = BlockingScheduler()
    scheduler.add_job(check_pending_approvals, "interval", minutes=30, id="check_approvals")
    scheduler.add_job(check_followups, "interval", minutes=60, id="check_followups")
    scheduler.add_job(sync_gmail_inbox, "interval", minutes=5, id="sync_gmail")

    logger.info("scheduler_started")
    try:
        scheduler.start()
    except KeyboardInterrupt:
        scheduler.shutdown()
        logger.info("scheduler_stopped")


def setup_logging_for_worker():
    from app.core.logging import setup_logging
    setup_logging()


if __name__ == "__main__":
    run_scheduler()
