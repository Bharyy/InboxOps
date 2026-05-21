import json

from app.services.audit import AuditService


class TestAuditService:
    def test_log_creates_entry(self, session):
        audit = AuditService(session)
        entry = audit.log("test.event", email_id=None, detail={"key": "value"})

        assert entry.id is not None
        assert entry.event == "test.event"
        assert entry.outcome == "success"
        assert json.loads(entry.detail) == {"key": "value"}

    def test_log_failure(self, session):
        audit = AuditService(session)
        entry = audit.log(
            "test.failure",
            outcome="failure",
            error_message="something broke",
        )
        assert entry.outcome == "failure"
        assert entry.error_message == "something broke"
