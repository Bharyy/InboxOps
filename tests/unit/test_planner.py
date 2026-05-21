from app.models.action import ActionType
from app.models.classification import EmailCategory
from app.schemas.priority import PriorityResult
from app.services.planner import PlannerService


def _make_priority(urgency=3, bv=3) -> PriorityResult:
    return PriorityResult(
        urgency=urgency, business_value=bv, priority_score=urgency * bv, factors={}
    )


class TestPlannerService:
    def setup_method(self):
        self.planner = PlannerService.__new__(PlannerService)
        from app.core.config import get_settings
        self.planner.settings = get_settings()

    def test_lead_creates_crm_notion_reply_followup(self):
        result = self.planner.plan(
            EmailCategory.LEAD, _make_priority(), "lead@co.com", "Interested"
        )
        types = [a.action_type for a in result.actions]
        assert ActionType.CREATE_CRM_ENTRY in types
        assert ActionType.CREATE_NOTION_TASK in types
        assert ActionType.DRAFT_REPLY in types
        assert ActionType.SCHEDULE_FOLLOWUP in types

    def test_support_creates_notion_and_reply(self):
        result = self.planner.plan(
            EmailCategory.SUPPORT, _make_priority(), "user@co.com", "Bug"
        )
        types = [a.action_type for a in result.actions]
        assert ActionType.CREATE_NOTION_TASK in types
        assert ActionType.DRAFT_REPLY in types

    def test_high_urgency_support_escalates(self):
        result = self.planner.plan(
            EmailCategory.SUPPORT, _make_priority(urgency=4), "user@co.com", "Critical bug"
        )
        types = [a.action_type for a in result.actions]
        assert ActionType.ESCALATE in types

    def test_invoice_marked_for_review(self):
        result = self.planner.plan(
            EmailCategory.INVOICE, _make_priority(), "billing@co.com", "Invoice"
        )
        types = [a.action_type for a in result.actions]
        assert ActionType.MARK_FOR_REVIEW in types

    def test_low_priority_only_crm(self):
        result = self.planner.plan(
            EmailCategory.LOW_PRIORITY, _make_priority(1, 1), "spam@co.com", "Newsletter"
        )
        types = [a.action_type for a in result.actions]
        assert types == [ActionType.CREATE_CRM_ENTRY]

    def test_every_plan_includes_crm_entry(self):
        for category in EmailCategory:
            result = self.planner.plan(category, _make_priority(), "t@t.com", "Test")
            types = [a.action_type for a in result.actions]
            assert ActionType.CREATE_CRM_ENTRY in types
