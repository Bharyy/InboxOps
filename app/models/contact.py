import enum
from datetime import datetime

from sqlmodel import Field, SQLModel


class ContactStatus(str, enum.Enum):
    NEW = "new"
    ACTIVE = "active"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    INACTIVE = "inactive"


class Contact(SQLModel, table=True):
    __tablename__ = "contacts"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    name: str = Field(default="")
    company: str = Field(default="")
    source: str = Field(default="email", description="How we first encountered them")
    status: str = Field(default=ContactStatus.NEW.value)
    priority: int = Field(default=0)
    notes: str = Field(default="")
    first_seen_at: datetime = Field(default_factory=datetime.utcnow)
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    email_count: int = Field(default=1)
