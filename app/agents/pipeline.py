"""
Core processing pipeline: ingest -> classify -> score -> plan -> execute -> report.

This is a linear pipeline, not a graph — the workflow is sequential and deterministic.
Each step receives the outputs of previous steps and produces structured results.
"""

import json
from datetime import datetime

from sqlmodel import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.notion import NotionAdapter
from app.models.action import Action, ActionPlan, ActionPlanStatus, ActionStatus, ActionType
from app.models.classification import Classification, EmailCategory
from app.models.draft_reply import DraftReply
from app.models.email import Email, EmailStatus
from app.models.priority import PriorityScore
from app.schemas.email import EmailProcessResult
from app.services.audit import AuditService
from app.services.classifier import ClassifierService
from app.services.crm import CRMService
from app.services.drafter import DrafterService
from app.services.planner import PlannerService
from app.services.reporter import ReporterService
from app.services.scorer import ScorerService

logger = get_logger(__name__)


class EmailPipeline:
    def __init__(self, session: Session):
        self.session = session
        self.settings = get_settings()
        self.audit = AuditService(session)
        self.classifier = ClassifierService()
        self.scorer = ScorerService()
        self.planner = PlannerService()
        self.drafter = DrafterService()
        self.crm = CRMService(session)
        self.reporter = ReporterService(session)
        self.notion = NotionAdapter()

    def process(self, email: Email) -> EmailProcessResult:
        logger.info("pipeline_start", email_id=email.id, message_id=email.message_id)

        email.status = EmailStatus.PROCESSING.value
        self.session.add(email)
        self.session.commit()

        try:
            classification = self._classify(email)
            priority = self._score(email, classification)
            plan, actions = self._plan_and_persist(email, classification, priority)
            self._execute_immediate_actions(email, classification, plan, actions)
            self._generate_report(email)

            email.status = EmailStatus.PROCESSED.value
            email.processed_at = datetime.utcnow()
            self.session.add(email)
            self.session.commit()

            approval_required = any(a.approval_required for a in actions)
            category = classification.category
            if hasattr(category, "value"):
                category = category.value

            result = EmailProcessResult(
                email_id=email.id,
                message_id=email.message_id,
                category=category,
                confidence=classification.confidence,
                priority_score=priority.priority_score,
                actions_planned=[
                    a.action_type.value if hasattr(a.action_type, "value") else a.action_type
                    for a in actions
                ],
                approval_required=approval_required,
            )

            self.audit.log("pipeline.completed", email_id=email.id, detail=result.model_dump())
            logger.info("pipeline_complete", email_id=email.id)
            return result

        except Exception as e:
            email.status = EmailStatus.FAILED.value
            self.session.add(email)
            self.session.commit()
            self.audit.log(
                "pipeline.failed", email_id=email.id, outcome="failure", error_message=str(e)
            )
            logger.error("pipeline_failed", email_id=email.id, error=str(e))
            raise

    def _classify(self, email: Email) -> Classification:
        try:
            result = self.classifier.classify(email.sender, email.subject, email.body_text)
        except Exception:
            logger.warning("ai_classification_failed_using_fallback", email_id=email.id)
            result = self.classifier.classify_fallback(
                email.sender, email.subject, email.body_text
            )

        classification = Classification(
            email_id=email.id,
            category=result.category.value,
            confidence=result.confidence,
            reasoning=result.reasoning,
        )
        self.session.add(classification)
        self.session.commit()
        self.session.refresh(classification)

        self.audit.log(
            "email.classified",
            email_id=email.id,
            detail={"category": result.category.value, "confidence": result.confidence},
        )
        return classification

    def _score(self, email: Email, classification: Classification) -> PriorityScore:
        category = EmailCategory(classification.category)
        result = self.scorer.score(
            category=category,
            sender=email.sender,
            subject=email.subject,
            body=email.body_text,
            confidence=classification.confidence,
        )

        priority = PriorityScore(
            email_id=email.id,
            urgency=result.urgency,
            business_value=result.business_value,
            priority_score=result.priority_score,
            factors=json.dumps(result.factors),
        )
        self.session.add(priority)
        self.session.commit()
        self.session.refresh(priority)

        self.audit.log(
            "email.scored",
            email_id=email.id,
            detail={"score": result.priority_score, "urgency": result.urgency},
        )
        return priority

    def _plan_and_persist(
        self, email: Email, classification: Classification, priority: PriorityScore
    ) -> tuple[ActionPlan, list[Action]]:
        category = EmailCategory(classification.category)
        result = self.planner.plan(
            category=category,
            priority=self.scorer.score(
                category,
                email.sender,
                email.subject,
                email.body_text,
                classification.confidence,
            ),
            sender=email.sender,
            subject=email.subject,
        )

        plan = ActionPlan(
            email_id=email.id,
            actions_summary=result.summary,
            status=ActionPlanStatus.PLANNED.value,
        )
        self.session.add(plan)
        self.session.commit()
        self.session.refresh(plan)

        actions: list[Action] = []
        for planned in result.actions:
            status = (
                ActionStatus.AWAITING_APPROVAL.value
                if planned.approval_required
                else ActionStatus.PENDING.value
            )
            action = Action(
                plan_id=plan.id,
                email_id=email.id,
                action_type=planned.action_type.value,
                payload=json.dumps(planned.payload),
                approval_required=planned.approval_required,
                status=status,
            )
            self.session.add(action)
            actions.append(action)

        self.session.commit()
        for a in actions:
            self.session.refresh(a)

        self.audit.log(
            "plan.created",
            email_id=email.id,
            detail={"plan_id": plan.id, "action_count": len(actions)},
        )
        return plan, actions

    def _execute_immediate_actions(
        self,
        email: Email,
        classification: Classification,
        plan: ActionPlan,
        actions: list[Action],
    ) -> None:
        plan.status = ActionPlanStatus.IN_PROGRESS.value
        self.session.add(plan)
        self.session.commit()

        for action in actions:
            if action.approval_required:
                continue

            try:
                self._execute_action(email, classification, action)
            except Exception as e:
                action.status = ActionStatus.FAILED.value
                action.error = str(e)
                self.session.add(action)
                self.session.commit()
                self.audit.log(
                    "action.failed",
                    email_id=email.id,
                    action_id=action.id,
                    outcome="failure",
                    error_message=str(e),
                )

        all_done = all(
            a.status in (ActionStatus.EXECUTED.value, ActionStatus.FAILED.value, ActionStatus.AWAITING_APPROVAL.value)
            for a in actions
        )
        if all_done and not any(a.status == ActionStatus.AWAITING_APPROVAL.value for a in actions):
            plan.status = ActionPlanStatus.COMPLETED.value
            plan.completed_at = datetime.utcnow()
        self.session.add(plan)
        self.session.commit()

    def _execute_action(self, email: Email, classification: Classification, action: Action) -> None:
        action_type_str = action.action_type
        if hasattr(action_type_str, "value"):
            action_type_str = action_type_str.value
        action_type = ActionType(action_type_str)
        payload = json.loads(action.payload) if isinstance(action.payload, str) else action.payload
        category = EmailCategory(classification.category)

        match action_type:
            case ActionType.CREATE_CRM_ENTRY:
                self.crm.upsert_contact(email=email.sender, category=category)

            case ActionType.DRAFT_REPLY:
                tone = payload.get("tone", "professional")
                intent = payload.get("intent", "")
                try:
                    subject, body = self.drafter.draft_reply(
                        email.sender, email.subject, email.body_text,
                        category, tone, intent,
                    )
                except Exception:
                    subject, body = self.drafter.draft_reply_fallback(
                        email.sender, email.subject, category,
                    )

                draft = DraftReply(
                    email_id=email.id,
                    action_id=action.id,
                    subject=subject,
                    body=body,
                    tone=tone,
                )
                self.session.add(draft)

            case ActionType.CREATE_NOTION_TASK:
                try:
                    self.notion.create_task(
                        title=payload.get("title", email.subject),
                        tag=payload.get("tag", ""),
                        email_id=str(email.id),
                        priority=payload.get("priority", "medium"),
                    )
                except Exception as e:
                    logger.warning("notion_integration_skipped", error=str(e))

            case ActionType.MARK_FOR_REVIEW | ActionType.SCHEDULE_FOLLOWUP | ActionType.ESCALATE:
                pass

        action.status = ActionStatus.EXECUTED.value
        action.executed_at = datetime.utcnow()
        action.result = json.dumps({"status": "ok"})
        self.session.add(action)
        self.session.commit()

        self.audit.log(
            "action.executed",
            email_id=email.id,
            action_id=action.id,
            detail={"type": action_type.value},
        )

    def _generate_report(self, email: Email) -> None:
        try:
            report = self.reporter.build_email_report(email.id)
            self.reporter.save_reports(report)
        except Exception as e:
            logger.warning("report_generation_failed", email_id=email.id, error=str(e))
