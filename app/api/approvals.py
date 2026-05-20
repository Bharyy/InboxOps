from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.agents.pipeline import EmailPipeline
from app.api.deps import get_db
from app.core.logging import get_logger
from app.models.action import Action, ActionPlan, ActionPlanStatus, ActionStatus
from app.models.classification import Classification
from app.models.email import Email
from app.schemas.action import ActionResponse, ApprovalRequest
from app.services.audit import AuditService

logger = get_logger(__name__)
router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/pending", response_model=list[ActionResponse])
def list_pending_approvals(session: Session = Depends(get_db)):
    actions = session.exec(
        select(Action).where(Action.status == ActionStatus.AWAITING_APPROVAL.value)
    ).all()
    return actions


@router.post("/{action_id}", response_model=ActionResponse)
def approve_or_reject(action_id: int, body: ApprovalRequest, session: Session = Depends(get_db)):
    action = session.get(Action, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    if action.status != ActionStatus.AWAITING_APPROVAL.value:
        raise HTTPException(status_code=409, detail=f"Action is {action.status}, not awaiting approval")

    audit = AuditService(session)

    if body.approved:
        action.status = ActionStatus.APPROVED.value
        action.approved_by = body.approved_by
        action.approved_at = datetime.utcnow()
        session.add(action)
        session.commit()

        email = session.get(Email, action.email_id)
        classification = session.exec(
            select(Classification).where(Classification.email_id == action.email_id)
        ).first()

        pipeline = EmailPipeline(session)
        try:
            pipeline._execute_action(email, classification, action)
            audit.log("action.approved_and_executed", email_id=email.id, action_id=action.id,
                      detail={"approved_by": body.approved_by})
        except Exception as e:
            action.status = ActionStatus.FAILED.value
            action.error = str(e)
            session.add(action)
            session.commit()
            audit.log("action.execution_failed", email_id=email.id, action_id=action.id,
                      outcome="failure", error_message=str(e))

        plan = session.get(ActionPlan, action.plan_id)
        if plan:
            plan_actions = session.exec(select(Action).where(Action.plan_id == plan.id)).all()
            if all(a.status in (ActionStatus.EXECUTED.value, ActionStatus.FAILED.value) for a in plan_actions):
                plan.status = ActionPlanStatus.COMPLETED.value
                plan.completed_at = datetime.utcnow()
                session.add(plan)
                session.commit()
    else:
        action.status = ActionStatus.REJECTED.value
        action.approved_by = body.approved_by
        action.approved_at = datetime.utcnow()
        session.add(action)
        session.commit()
        audit.log("action.rejected", email_id=action.email_id, action_id=action.id,
                  detail={"rejected_by": body.approved_by})

    session.refresh(action)
    return action
