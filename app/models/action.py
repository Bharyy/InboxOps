import enum
from datetime import datetime

from sqlmodel import Field, SQLModel


class ActionPlanStatus(str, enum.Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ActionType(str, enum.Enum):
    CREATE_NOTION_TASK = "create_notion_task"
    DRAFT_REPLY = "draft_reply"
    CREATE_CRM_ENTRY = "create_crm_entry"
    MARK_FOR_REVIEW = "mark_for_review"
    SCHEDULE_FOLLOWUP = "schedule_followup"
    ESCALATE = "escalate"


class ActionStatus(str, enum.Enum):
    PENDING = "pending"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


class ActionPlan(SQLModel, table=True):
    __tablename__ = "action_plans"

    id: int | None = Field(default=None, primary_key=True)
    email_id: int = Field(foreign_key="emails.id", index=True)
    actions_summary: str = Field(default="", description="Human-readable plan summary")
    status: str = Field(default=ActionPlanStatus.PLANNED.value)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = Field(default=None)


class Action(SQLModel, table=True):
    __tablename__ = "actions"

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="action_plans.id", index=True)
    email_id: int = Field(foreign_key="emails.id", index=True)
    action_type: str = Field(description="ActionType value")
    payload: str = Field(default="{}", description="JSON action parameters")
    status: str = Field(default=ActionStatus.PENDING.value)
    approval_required: bool = Field(default=False)
    approved_by: str | None = Field(default=None)
    approved_at: datetime | None = Field(default=None)
    executed_at: datetime | None = Field(default=None)
    result: str | None = Field(default=None, description="JSON execution result")
    error: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
