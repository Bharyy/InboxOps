from app.models.classification import EmailCategory
from app.services.classifier import ClassifierService


class TestClassifierFallback:
    def setup_method(self):
        self.classifier = ClassifierService.__new__(ClassifierService)

    def test_meeting_keywords(self):
        result = self.classifier.classify_fallback(
            sender="alice@example.com",
            subject="Can we schedule a meeting?",
            body="I'd like to set up a call to discuss the project.",
        )
        assert result.category == EmailCategory.MEETING_REQUEST
        assert result.confidence == 0.6

    def test_invoice_keywords(self):
        result = self.classifier.classify_fallback(
            sender="billing@vendor.com",
            subject="Invoice #1234",
            body="Please find attached your invoice for payment.",
        )
        assert result.category == EmailCategory.INVOICE

    def test_support_keywords(self):
        result = self.classifier.classify_fallback(
            sender="user@client.com",
            subject="Bug report: login not working",
            body="I'm experiencing an issue with the login page. It shows an error.",
        )
        assert result.category == EmailCategory.SUPPORT

    def test_lead_keywords(self):
        result = self.classifier.classify_fallback(
            sender="vp@bigcorp.com",
            subject="Interested in your platform",
            body="We're evaluating solutions and would like to discuss pricing.",
        )
        assert result.category == EmailCategory.LEAD

    def test_internal_task_keywords(self):
        result = self.classifier.classify_fallback(
            sender="teammate@company.com",
            subject="Sprint task assignment",
            body="Please update the documentation before the standup.",
        )
        assert result.category == EmailCategory.INTERNAL_TASK

    def test_default_to_low_priority(self):
        result = self.classifier.classify_fallback(
            sender="random@example.com",
            subject="Hello",
            body="Just wanted to say hi.",
        )
        assert result.category == EmailCategory.LOW_PRIORITY
        assert result.confidence == 0.5
