import json
from datetime import datetime
from pathlib import Path

from sqlmodel import Session, select

from app.core.logging import get_logger
from app.models.action import Action, ActionPlan
from app.models.classification import Classification
from app.models.email import Email
from app.models.priority import PriorityScore
from app.schemas.report import BatchReport, EmailReport

logger = get_logger(__name__)


class ReporterService:
    def __init__(self, session: Session):
        self.session = session

    def build_email_report(self, email_id: int) -> EmailReport:
        email = self.session.get(Email, email_id)
        if not email:
            raise ValueError(f"Email {email_id} not found")

        classification = self.session.exec(
            select(Classification).where(Classification.email_id == email_id)
        ).first()
        priority = self.session.exec(
            select(PriorityScore).where(PriorityScore.email_id == email_id)
        ).first()
        plan = self.session.exec(
            select(ActionPlan).where(ActionPlan.email_id == email_id)
        ).first()

        actions = []
        approval_needed = False
        if plan:
            db_actions = self.session.exec(
                select(Action).where(Action.plan_id == plan.id)
            ).all()
            for a in db_actions:
                actions.append({
                    "type": str(a.action_type),
                    "status": str(a.status),
                    "approval_required": a.approval_required,
                })
                if a.approval_required:
                    approval_needed = True

        return EmailReport(
            email_id=email.id,
            message_id=email.message_id,
            subject=email.subject,
            sender=email.sender,
            received_at=email.received_at,
            category=str(classification.category) if classification else "unknown",
            confidence=classification.confidence if classification else 0.0,
            reasoning=classification.reasoning if classification else "",
            urgency=priority.urgency if priority else 0,
            business_value=priority.business_value if priority else 0,
            priority_score=priority.priority_score if priority else 0.0,
            actions=actions,
            approval_needed=approval_needed,
            processed_at=email.processed_at,
        )

    def build_batch_report(self, email_ids: list[int]) -> BatchReport:
        emails = [self.build_email_report(eid) for eid in email_ids]

        by_category: dict[str, int] = {}
        by_priority: dict[str, int] = {}
        pending_approvals = 0

        for report in emails:
            by_category[report.category] = by_category.get(report.category, 0) + 1
            bucket = "high" if report.priority_score >= 15 else "medium" if report.priority_score >= 6 else "low"
            by_priority[bucket] = by_priority.get(bucket, 0) + 1
            if report.approval_needed:
                pending_approvals += 1

        return BatchReport(
            generated_at=datetime.utcnow(),
            total_processed=len(emails),
            by_category=by_category,
            by_priority=by_priority,
            pending_approvals=pending_approvals,
            emails=emails,
        )

    def to_markdown(self, report: EmailReport) -> str:
        lines = [
            f"# Email Report: {report.subject}",
            "",
            f"**From:** {report.sender}",
            f"**Received:** {report.received_at.isoformat()}",
            f"**Processed:** {report.processed_at.isoformat() if report.processed_at else 'N/A'}",
            "",
            "## Classification",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| Category | {report.category} |",
            f"| Confidence | {report.confidence:.0%} |",
            f"| Reasoning | {report.reasoning} |",
            "",
            "## Priority",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| Urgency | {report.urgency}/5 |",
            f"| Business Value | {report.business_value}/5 |",
            f"| Score | {report.priority_score}/25 |",
            "",
            "## Actions",
            "",
        ]

        if report.actions:
            lines.append("| Action | Status | Approval |")
            lines.append("|--------|--------|----------|")
            for action in report.actions:
                lines.append(
                    f"| {action['type']} | {action['status']} | "
                    f"{'Required' if action['approval_required'] else 'Auto'} |"
                )
        else:
            lines.append("_No actions planned._")

        if report.approval_needed:
            lines.extend(["", "> **Approval required** before some actions can execute."])

        return "\n".join(lines)

    def save_reports(self, report: EmailReport, output_dir: str = "reports") -> tuple[str, str]:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        base = f"{output_dir}/email_{report.email_id}"

        md_path = f"{base}.md"
        with open(md_path, "w") as f:
            f.write(self.to_markdown(report))

        json_path = f"{base}.json"
        with open(json_path, "w") as f:
            json.dump(report.model_dump(mode="json"), f, indent=2, default=str)

        logger.info("reports_saved", email_id=report.email_id, md=md_path, json=json_path)
        return md_path, json_path
