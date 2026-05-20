"""Import all models so SQLModel.metadata.create_all() picks them up."""

from app.models.action import Action, ActionPlan  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.classification import Classification  # noqa: F401
from app.models.contact import Contact  # noqa: F401
from app.models.draft_reply import DraftReply  # noqa: F401
from app.models.email import Email  # noqa: F401
from app.models.priority import PriorityScore  # noqa: F401
