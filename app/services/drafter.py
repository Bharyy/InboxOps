import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.classification import EmailCategory

logger = get_logger(__name__)

DRAFT_SYSTEM_PROMPT = """You are a professional email assistant for a business operations team.
Draft a concise, appropriate reply to the email below.
Match the requested tone. Keep the reply under 150 words.
Do not include a subject line — just the body text.
Do not fabricate specific details (dates, prices) that weren't in the original email.
Sign off as "The InboxOps Team"."""


class DrafterService:
    def __init__(self):
        settings = get_settings()
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.classifier_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def draft_reply(
        self,
        sender: str,
        subject: str,
        body: str,
        category: EmailCategory,
        tone: str = "professional",
        intent: str = "",
    ) -> tuple[str, str]:
        """Returns (reply_subject, reply_body)."""
        user_prompt = (
            f"Original email:\nFrom: {sender}\nSubject: {subject}\n\n{body[:2000]}\n\n"
            f"Category: {category.value}\nTone: {tone}\nIntent: {intent}"
        )

        logger.info("drafting_reply", sender=sender, tone=tone)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            system=DRAFT_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        reply_body = response.content[0].text.strip()
        reply_subject = f"Re: {subject}" if not subject.lower().startswith("re:") else subject

        logger.info("draft_complete", reply_length=len(reply_body))
        return reply_subject, reply_body

    def draft_reply_fallback(
        self,
        sender: str,
        subject: str,
        category: EmailCategory,
    ) -> tuple[str, str]:
        """Template-based fallback when AI is unavailable."""
        templates = {
            EmailCategory.LEAD: (
                "Thank you for reaching out. We've received your message and a team member "
                "will follow up with you shortly to discuss next steps."
            ),
            EmailCategory.SUPPORT: (
                "We've received your support request and are looking into it. "
                "A team member will get back to you with an update soon."
            ),
            EmailCategory.MEETING_REQUEST: (
                "Thank you for your meeting request. We'll review our availability "
                "and get back to you with some suggested times."
            ),
        }

        reply_body = templates.get(
            category,
            "Thank you for your email. We've received it and will respond shortly.",
        )
        reply_body += "\n\nBest regards,\nThe InboxOps Team"
        reply_subject = f"Re: {subject}" if not subject.lower().startswith("re:") else subject

        return reply_subject, reply_body
