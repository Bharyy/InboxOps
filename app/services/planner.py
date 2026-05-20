from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.action import ActionType
from app.models.classification import EmailCategory
from app.schemas.action import ActionPlanResult, PlannedAction
from app.schemas.priority import PriorityResult

logger = get_logger(__name__)


class PlannerService:
    def __init__(self):
        self.settings = get_settings()

    def plan(
        self,
        category: EmailCategory,
        priority: PriorityResult,
        sender: str,
        subject: str,
    ) -> ActionPlanResult:
        actions: list[PlannedAction] = []

        # Every processed email gets a CRM entry
        actions.append(PlannedAction(
            action_type=ActionType.CREATE_CRM_ENTRY,
            payload={"sender": sender, "category": category.value},
        ))

        # Category-specific actions
        match category:
            case EmailCategory.LEAD:
                actions.append(PlannedAction(
                    action_type=ActionType.CREATE_NOTION_TASK,
                    payload={"title": f"Follow up: {subject[:80]}", "tag": "lead"},
                    approval_required=self.settings.require_approval_for_notion,
                ))
                actions.append(PlannedAction(
                    action_type=ActionType.DRAFT_REPLY,
                    payload={"tone": "friendly-professional", "intent": "acknowledge and schedule call"},
                    approval_required=self.settings.require_approval_for_replies,
                ))
                actions.append(PlannedAction(
                    action_type=ActionType.SCHEDULE_FOLLOWUP,
                    payload={"delay_hours": 48, "reason": "lead nurture"},
                ))

            case EmailCategory.SUPPORT:
                actions.append(PlannedAction(
                    action_type=ActionType.CREATE_NOTION_TASK,
                    payload={"title": f"Support: {subject[:80]}", "tag": "support"},
                    approval_required=self.settings.require_approval_for_notion,
                ))
                if priority.urgency >= 4:
                    actions.append(PlannedAction(
                        action_type=ActionType.ESCALATE,
                        payload={"reason": "high-urgency support request"},
                    ))
                actions.append(PlannedAction(
                    action_type=ActionType.DRAFT_REPLY,
                    payload={"tone": "empathetic", "intent": "acknowledge and provide timeline"},
                    approval_required=self.settings.require_approval_for_replies,
                ))

            case EmailCategory.MEETING_REQUEST:
                actions.append(PlannedAction(
                    action_type=ActionType.DRAFT_REPLY,
                    payload={"tone": "professional", "intent": "suggest availability"},
                    approval_required=self.settings.require_approval_for_replies,
                ))
                actions.append(PlannedAction(
                    action_type=ActionType.SCHEDULE_FOLLOWUP,
                    payload={"delay_hours": 24, "reason": "meeting confirmation check"},
                ))

            case EmailCategory.INVOICE:
                actions.append(PlannedAction(
                    action_type=ActionType.MARK_FOR_REVIEW,
                    payload={"review_type": "finance"},
                ))
                actions.append(PlannedAction(
                    action_type=ActionType.CREATE_NOTION_TASK,
                    payload={"title": f"Review invoice: {subject[:80]}", "tag": "billing"},
                    approval_required=self.settings.require_approval_for_notion,
                ))

            case EmailCategory.INTERNAL_TASK:
                actions.append(PlannedAction(
                    action_type=ActionType.CREATE_NOTION_TASK,
                    payload={"title": f"Task: {subject[:80]}", "tag": "internal"},
                    approval_required=self.settings.require_approval_for_notion,
                ))

            case EmailCategory.LOW_PRIORITY:
                # No additional actions beyond CRM entry
                pass

        action_types = [a.action_type.value for a in actions]
        summary = f"Plan for {category.value} email: {', '.join(action_types)}"

        logger.info("plan_created", category=category.value, action_count=len(actions))

        return ActionPlanResult(summary=summary, actions=actions)
