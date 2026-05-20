from app.core.logging import get_logger
from app.models.classification import EmailCategory
from app.schemas.priority import PriorityResult

logger = get_logger(__name__)

# Scoring rubric: maps category to base urgency and business_value
CATEGORY_SCORES: dict[EmailCategory, tuple[int, int]] = {
    EmailCategory.LEAD: (3, 5),
    EmailCategory.SUPPORT: (4, 3),
    EmailCategory.MEETING_REQUEST: (3, 3),
    EmailCategory.INVOICE: (3, 4),
    EmailCategory.INTERNAL_TASK: (2, 2),
    EmailCategory.LOW_PRIORITY: (1, 1),
}

URGENCY_KEYWORDS = {
    5: ["urgent", "asap", "emergency", "critical", "immediately", "deadline today"],
    4: ["soon", "time-sensitive", "priority", "escalate", "end of day"],
    3: ["when you can", "this week", "follow up"],
}

VALUE_KEYWORDS = {
    5: ["enterprise", "contract", "revenue", "$", "deal", "budget"],
    4: ["pilot", "trial", "expansion", "renewal", "upgrade"],
    3: ["interested", "evaluating", "comparing"],
}


class ScorerService:
    def score(
        self, category: EmailCategory, sender: str, subject: str, body: str, confidence: float
    ) -> PriorityResult:
        base_urgency, base_value = CATEGORY_SCORES.get(category, (2, 2))
        text = f"{subject} {body}".lower()

        urgency = self._boost_from_keywords(base_urgency, text, URGENCY_KEYWORDS)
        business_value = self._boost_from_keywords(base_value, text, VALUE_KEYWORDS)

        # Reduce scores when classification confidence is low
        if confidence < 0.6:
            urgency = max(1, urgency - 1)

        priority_score = urgency * business_value

        factors = {
            "category": category.value,
            "base_urgency": base_urgency,
            "base_business_value": base_value,
            "final_urgency": urgency,
            "final_business_value": business_value,
            "confidence_penalty": confidence < 0.6,
        }

        logger.info("priority_scored", email_subject=subject[:60], score=priority_score)

        return PriorityResult(
            urgency=urgency,
            business_value=business_value,
            priority_score=priority_score,
            factors=factors,
        )

    def _boost_from_keywords(
        self, base: int, text: str, keyword_map: dict[int, list[str]]
    ) -> int:
        for level in sorted(keyword_map.keys(), reverse=True):
            if any(kw in text for kw in keyword_map[level]):
                return min(5, max(base, level))
        return base
