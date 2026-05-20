from datetime import datetime

from sqlmodel import Session, select

from app.core.logging import get_logger
from app.models.classification import EmailCategory
from app.models.contact import Contact, ContactStatus

logger = get_logger(__name__)

CATEGORY_TO_STATUS: dict[EmailCategory, ContactStatus] = {
    EmailCategory.LEAD: ContactStatus.NEW,
    EmailCategory.SUPPORT: ContactStatus.ACTIVE,
    EmailCategory.MEETING_REQUEST: ContactStatus.ACTIVE,
    EmailCategory.INVOICE: ContactStatus.ACTIVE,
    EmailCategory.INTERNAL_TASK: ContactStatus.ACTIVE,
    EmailCategory.LOW_PRIORITY: ContactStatus.INACTIVE,
}


class CRMService:
    def __init__(self, session: Session):
        self.session = session

    def upsert_contact(
        self,
        email: str,
        name: str = "",
        company: str = "",
        category: EmailCategory = EmailCategory.LOW_PRIORITY,
        priority: int = 0,
    ) -> Contact:
        statement = select(Contact).where(Contact.email == email)
        contact = self.session.exec(statement).first()

        if contact:
            contact.last_seen_at = datetime.utcnow()
            contact.email_count += 1
            if priority > contact.priority:
                contact.priority = priority
            if name and not contact.name:
                contact.name = name
            logger.info("contact_updated", email=email, total_emails=contact.email_count)
        else:
            status = CATEGORY_TO_STATUS.get(category, ContactStatus.NEW)
            contact = Contact(
                email=email,
                name=name,
                company=company,
                source="email",
                status=status.value,
                priority=priority,
            )
            self.session.add(contact)
            logger.info("contact_created", email=email, status=status.value)

        self.session.commit()
        self.session.refresh(contact)
        return contact
