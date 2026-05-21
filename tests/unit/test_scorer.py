from app.models.classification import EmailCategory
from app.services.scorer import ScorerService


class TestScorerService:
    def setup_method(self):
        self.scorer = ScorerService()

    def test_lead_base_scores(self):
        result = self.scorer.score(
            category=EmailCategory.LEAD,
            sender="lead@company.com",
            subject="General inquiry",
            body="Tell me more about your product.",
            confidence=0.9,
        )
        assert result.urgency == 3
        assert result.business_value == 5
        assert result.priority_score == 15

    def test_urgency_boost_from_keywords(self):
        result = self.scorer.score(
            category=EmailCategory.SUPPORT,
            sender="user@client.com",
            subject="URGENT: System down",
            body="This is critical, we need help immediately.",
            confidence=0.95,
        )
        assert result.urgency == 5
        assert result.priority_score == result.urgency * result.business_value

    def test_low_confidence_penalty(self):
        high_conf = self.scorer.score(
            EmailCategory.LEAD, "a@b.com", "Hi", "Hi there", confidence=0.9
        )
        low_conf = self.scorer.score(
            EmailCategory.LEAD, "a@b.com", "Hi", "Hi there", confidence=0.4
        )
        assert low_conf.urgency < high_conf.urgency

    def test_business_value_boost(self):
        result = self.scorer.score(
            category=EmailCategory.LEAD,
            sender="cto@enterprise.com",
            subject="Enterprise contract discussion",
            body="We'd like to discuss a contract for our 500-person team with a budget of $50k.",
            confidence=0.9,
        )
        assert result.business_value == 5

    def test_low_priority_scores_low(self):
        result = self.scorer.score(
            category=EmailCategory.LOW_PRIORITY,
            sender="spam@marketing.com",
            subject="Newsletter",
            body="Check out our latest deals.",
            confidence=0.8,
        )
        assert result.priority_score <= 5

    def test_score_range(self):
        for category in EmailCategory:
            result = self.scorer.score(
                category=category,
                sender="test@test.com",
                subject="Test",
                body="Test body",
                confidence=0.8,
            )
            assert 1 <= result.urgency <= 5
            assert 1 <= result.business_value <= 5
            assert 1 <= result.priority_score <= 25
