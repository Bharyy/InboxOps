"""
Load realistic sample emails into the database for development and demo.
Run with: python -m app.cli seed
"""

from datetime import datetime, timedelta

from sqlmodel import Session

from app.core.logging import setup_logging
from app.db.engine import create_tables, engine
from app.models.email import Email, EmailStatus

SAMPLE_EMAILS = [
    {
        "message_id": "demo-lead-001",
        "subject": "Partnership opportunity - Enterprise plan inquiry",
        "sender": "sarah.chen@techcorp.io",
        "recipients": "sales@inboxops.dev",
        "body_text": (
            "Hi team,\n\n"
            "I'm the VP of Engineering at TechCorp and we're evaluating tools for our "
            "operations workflow. We have a budget approved for Q3 and are looking at "
            "solutions that can handle 500+ team members.\n\n"
            "Could we schedule a call this week to discuss enterprise pricing?\n\n"
            "Best,\nSarah Chen"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=2),
    },
    {
        "message_id": "demo-support-001",
        "subject": "URGENT: API returning 500 errors since this morning",
        "sender": "mike.rodriguez@clientco.com",
        "recipients": "support@inboxops.dev",
        "body_text": (
            "Hi,\n\n"
            "Our integration has been failing since approximately 8am EST today. "
            "We're getting 500 Internal Server Error on the /api/v2/sync endpoint. "
            "This is blocking our production pipeline and we need this resolved ASAP.\n\n"
            "Error details attached. This is critical for us.\n\n"
            "Mike Rodriguez\nSenior Developer, ClientCo"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=1),
    },
    {
        "message_id": "demo-meeting-001",
        "subject": "Re: Follow up - Can we meet Thursday?",
        "sender": "jessica.park@acme.org",
        "recipients": "team@inboxops.dev",
        "body_text": (
            "Hi there,\n\n"
            "Thanks for the demo last week. Our team was impressed and we'd like to "
            "schedule a follow-up call to discuss implementation details.\n\n"
            "Would Thursday at 2pm or 3pm EST work for your team?\n\n"
            "Looking forward to it,\nJessica"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=4),
    },
    {
        "message_id": "demo-invoice-001",
        "subject": "Invoice #INV-2024-0847 - Payment due in 15 days",
        "sender": "billing@cloudhost.io",
        "recipients": "finance@inboxops.dev",
        "body_text": (
            "Dear Customer,\n\n"
            "Please find attached Invoice #INV-2024-0847 for your monthly "
            "infrastructure services.\n\n"
            "Amount due: $4,250.00\n"
            "Due date: 30 days from invoice date\n\n"
            "Please remit payment to the account on file.\n\n"
            "CloudHost Billing Team"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=6),
    },
    {
        "message_id": "demo-internal-001",
        "subject": "Action needed: Update onboarding docs for new hires",
        "sender": "alex.kumar@inboxops.dev",
        "recipients": "team@inboxops.dev",
        "body_text": (
            "Hey team,\n\n"
            "We have 3 new engineers starting next Monday. Can someone update the "
            "onboarding documentation? Specifically:\n\n"
            "1. Add the new staging environment URLs\n"
            "2. Update the VPN setup instructions\n"
            "3. Add the Notion workspace invite link\n\n"
            "Please get this done by Friday.\n\n"
            "Thanks,\nAlex"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=8),
    },
    {
        "message_id": "demo-spam-001",
        "subject": "You've been selected for an exclusive offer!",
        "sender": "newsletter@marketingblast.net",
        "recipients": "team@inboxops.dev",
        "body_text": (
            "Congratulations! You've been selected for our exclusive summer "
            "marketing package. Get 10x your leads with our proven system!\n\n"
            "Click here to claim your FREE trial.\n\n"
            "Unsubscribe: click here"
        ),
        "received_at": datetime.utcnow() - timedelta(hours=12),
    },
]


def seed_database():
    setup_logging()
    create_tables()

    with Session(engine) as session:
        for data in SAMPLE_EMAILS:
            existing = session.query(Email).filter(Email.message_id == data["message_id"]).first()
            if existing:
                continue

            email = Email(
                message_id=data["message_id"],
                subject=data["subject"],
                sender=data["sender"],
                recipients=data["recipients"],
                body_text=data["body_text"],
                received_at=data["received_at"],
                status=EmailStatus.PENDING,
            )
            session.add(email)

        session.commit()
        count = session.query(Email).count()
        print(f"Database seeded with {count} emails.")


if __name__ == "__main__":
    seed_database()
