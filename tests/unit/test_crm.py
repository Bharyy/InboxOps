from app.models.classification import EmailCategory
from app.models.contact import ContactStatus
from app.services.crm import CRMService


class TestCRMService:
    def test_create_new_contact(self, session):
        crm = CRMService(session)
        contact = crm.upsert_contact(
            email="new@example.com",
            name="New Person",
            category=EmailCategory.LEAD,
        )
        assert contact.id is not None
        assert contact.email == "new@example.com"
        assert contact.name == "New Person"
        assert contact.status == ContactStatus.NEW.value
        assert contact.email_count == 1

    def test_upsert_increments_count(self, session):
        crm = CRMService(session)
        crm.upsert_contact(email="repeat@example.com", category=EmailCategory.SUPPORT)
        contact = crm.upsert_contact(email="repeat@example.com", category=EmailCategory.SUPPORT)

        assert contact.email_count == 2

    def test_upsert_updates_priority(self, session):
        crm = CRMService(session)
        crm.upsert_contact(email="vip@example.com", priority=3)
        contact = crm.upsert_contact(email="vip@example.com", priority=10)

        assert contact.priority == 10

    def test_upsert_does_not_downgrade_priority(self, session):
        crm = CRMService(session)
        crm.upsert_contact(email="vip@example.com", priority=10)
        contact = crm.upsert_contact(email="vip@example.com", priority=2)

        assert contact.priority == 10
