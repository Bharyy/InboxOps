import json

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.classification import EmailCategory
from app.schemas.classification import ClassificationResult

logger = get_logger(__name__)

CLASSIFICATION_PROMPT = """You are an email classification system for a business operations team.
Classify the following email into exactly one category.

Categories:
- lead: Sales inquiry, partnership proposal, or business opportunity
- support: Customer issue, bug report, help request, or complaint
- meeting_request: Request to schedule a call, meeting, or demo
- invoice: Billing, payment, invoice, or financial document
- internal_task: Internal team request, task assignment, or process update
- low_priority: Newsletter, marketing, notification, spam, or irrelevant

Analyze the sender, subject, and body to determine the category.
Consider the tone, urgency, and business context."""

CLASSIFICATION_TOOL = {
    "name": "classify_email",
    "description": "Classify an email into a business category",
    "input_schema": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "enum": [c.value for c in EmailCategory],
                "description": "The email category",
            },
            "confidence": {
                "type": "number",
                "minimum": 0.0,
                "maximum": 1.0,
                "description": "Confidence score between 0 and 1",
            },
            "reasoning": {
                "type": "string",
                "description": "Brief explanation for the classification (1-2 sentences)",
            },
        },
        "required": ["category", "confidence", "reasoning"],
    },
}


class ClassifierService:
    def __init__(self):
        settings = get_settings()
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.classifier_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def classify(self, sender: str, subject: str, body: str) -> ClassificationResult:
        email_text = f"From: {sender}\nSubject: {subject}\n\n{body[:3000]}"

        logger.info("classifying_email", sender=sender, subject=subject[:80])

        response = self.client.messages.create(
            model=self.model,
            max_tokens=300,
            system=CLASSIFICATION_PROMPT,
            tools=[CLASSIFICATION_TOOL],
            tool_choice={"type": "tool", "name": "classify_email"},
            messages=[{"role": "user", "content": email_text}],
        )

        tool_block = next(b for b in response.content if b.type == "tool_use")
        result = ClassificationResult(
            category=EmailCategory(tool_block.input["category"]),
            confidence=tool_block.input["confidence"],
            reasoning=tool_block.input["reasoning"],
        )

        logger.info(
            "classification_complete",
            category=result.category.value,
            confidence=result.confidence,
        )
        return result

    def classify_fallback(self, sender: str, subject: str, body: str) -> ClassificationResult:
        """Rule-based fallback when AI is unavailable."""
        text = f"{subject} {body}".lower()

        rules = [
            (EmailCategory.MEETING_REQUEST, ["schedule", "meeting", "calendar", "call", "demo", "availability"]),
            (EmailCategory.INVOICE, ["invoice", "payment", "billing", "receipt", "amount due"]),
            (EmailCategory.SUPPORT, ["help", "issue", "bug", "broken", "error", "not working", "urgent"]),
            (EmailCategory.LEAD, ["interested", "pricing", "proposal", "partnership", "opportunity", "quote"]),
            (EmailCategory.INTERNAL_TASK, ["task", "assign", "todo", "update", "standup", "sprint"]),
        ]

        for category, keywords in rules:
            if any(kw in text for kw in keywords):
                return ClassificationResult(
                    category=category,
                    confidence=0.6,
                    reasoning=f"Rule-based: matched keywords for {category.value}",
                )

        return ClassificationResult(
            category=EmailCategory.LOW_PRIORITY,
            confidence=0.5,
            reasoning="No strong signals detected; defaulting to low priority",
        )
