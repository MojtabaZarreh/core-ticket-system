from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from models.base import Base
from models.support_service import SupportService
import uuid
from datetime import datetime
from models.user import User
from models.department import Department

class Status:
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    
class Priority:
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND external_user_id IS NULL) OR "
            "(user_id IS NULL AND support_service_id IS NOT NULL "
            "AND external_user_id IS NOT NULL)",
            name="ck_tickets_owner",
        ),
        Index("ix_tickets_external_owner", "support_service_id", "external_user_id"),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uuid: Mapped[str] = mapped_column(String(120), unique=True, default=lambda: str(uuid.uuid4()), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default=Priority.LOW, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=Status.OPEN, nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    external_user_id: Mapped[str | None] = mapped_column(String(128))
    assigned_agent_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    user: Mapped[User | None] = relationship(foreign_keys=[user_id])
    assigned_agent: Mapped["User"] = relationship(foreign_keys=[assigned_agent_id])
    assigned_department_id: Mapped[int | None] = mapped_column(ForeignKey("Department.id"))
    assigned_department: Mapped[Department | None] = relationship(foreign_keys=[assigned_department_id])
    support_service_id: Mapped[int | None] = mapped_column(
        ForeignKey("support_services.id", name="fk_tickets_support_service_id"), index=True
    )
    support_service: Mapped[SupportService | None] = relationship(foreign_keys=[support_service_id])
    messages: Mapped[list["Message"]] = relationship(back_populates="ticket", cascade="all, delete")
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow(), onupdate=lambda: datetime.utcnow())