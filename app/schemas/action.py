from datetime import datetime

from pydantic import BaseModel

from app.models.action import ActionStatus, ActionType


class PlannedAction(BaseModel):
    action_type: ActionType
    payload: dict = {}
    approval_required: bool = False


class ActionPlanResult(BaseModel):
    summary: str
    actions: list[PlannedAction]


class ActionResponse(BaseModel):
    id: int
    plan_id: int
    email_id: int
    action_type: str
    status: str
    approval_required: bool
    executed_at: datetime | None = None

    model_config = {"from_attributes": True}


class ApprovalRequest(BaseModel):
    approved: bool
    approved_by: str = "operator"
