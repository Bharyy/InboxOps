"""
Integration tests for the email processing pipeline.
Uses the rule-based fallback classifier to avoid needing an API key.
"""

from unittest.mock import patch

from sqlmodel import select

from app.agents.pipeline import EmailPipeline
from app.models.action import Action, ActionPlan
from app.models.audit import AuditLog
from app.models.classification import Classification, EmailCategory
from app.models.contact import Contact
from app.models.email import Email, EmailStatus
from app.models.priority import PriorityScore


def _create_email(session, **overrides) -> Email:
    defaults = {
        "message_id": "test-001",
        "subject": "Test email",
        "sender": "test@example.com",
        "body_text": "Test body",
        "status": EmailStatus.PENDING.value,
    }
    defaults.update(overrides)
    email = Email(**defaults)
    session.add(email)
    session.commit()
    session.refresh(email)
    return email


def _pipeline_patches():
    """Common patches to avoid external API calls."""
    return [
        patch("app.services.classifier.ClassifierService.classify", side_effect=Exception("No API key")),
        patch("app.services.drafter.DrafterService.draft_reply", side_effect=Exception("No API key")),
        patch("app.integrations.notion.NotionAdapter.create_task", return_value={"id": "notion-1"}),
    ]


class TestPipelineIntegration:
    def test_lead_email_full_pipeline(self, session):
        with patch("app.services.classifier.ClassifierService.classify", side_effect=Exception("No key")), \
             patch("app.services.drafter.DrafterService.draft_reply", side_effect=Exception("No key")), \
             patch("app.integrations.notion.NotionAdapter.create_task", return_value={}):

            email = _create_email(
                session,
                message_id="lead-test-001",
                subject="Interested in your platform pricing",
                sender="buyer@bigcorp.com",
                body_text="We're interested in your pricing for our 200-person team.",
            )

            pipeline = EmailPipeline(session)
            result = pipeline.process(email)

            assert result.category == EmailCategory.LEAD.value
            assert result.priority_score > 0
            assert "create_crm_entry" in result.actions_planned
            assert email.status == EmailStatus.PROCESSED.value

            classification = session.exec(
                select(Classification).where(Classification.email_id == email.id)
            ).first()
            assert classification is not None
            assert classification.category == EmailCategory.LEAD.value

            priority = session.exec(
                select(PriorityScore).where(PriorityScore.email_id == email.id)
            ).first()
            assert priority is not None

            plan = session.exec(
                select(ActionPlan).where(ActionPlan.email_id == email.id)
            ).first()
            assert plan is not None

            contact = session.exec(
                select(Contact).where(Contact.email == "buyer@bigcorp.com")
            ).first()
            assert contact is not None

    def test_support_email_creates_audit_trail(self, session):
        with patch("app.services.classifier.ClassifierService.classify", side_effect=Exception("No key")), \
             patch("app.services.drafter.DrafterService.draft_reply", side_effect=Exception("No key")), \
             patch("app.integrations.notion.NotionAdapter.create_task", return_value={}):

            email = _create_email(
                session,
                message_id="support-test-001",
                subject="Bug: not working after update",
                sender="user@client.com",
                body_text="Our system has an issue since the last update.",
            )

            pipeline = EmailPipeline(session)
            pipeline.process(email)

            logs = session.exec(
                select(AuditLog).where(AuditLog.email_id == email.id)
            ).all()
            events = [log.event for log in logs]

            assert "email.classified" in events
            assert "email.scored" in events
            assert "plan.created" in events
            assert "pipeline.completed" in events

    def test_low_priority_email_minimal_actions(self, session):
        with patch("app.services.classifier.ClassifierService.classify", side_effect=Exception("No key")), \
             patch("app.services.drafter.DrafterService.draft_reply", side_effect=Exception("No key")), \
             patch("app.integrations.notion.NotionAdapter.create_task", return_value={}):

            email = _create_email(
                session,
                message_id="spam-test-001",
                subject="Weekly digest from TechNews",
                sender="promo@marketing.net",
                body_text="Here are the top stories from this week.",
            )

            pipeline = EmailPipeline(session)
            result = pipeline.process(email)

            assert result.category == EmailCategory.LOW_PRIORITY.value
            actions = session.exec(
                select(Action).where(Action.email_id == email.id)
            ).all()
            assert len(actions) == 1
