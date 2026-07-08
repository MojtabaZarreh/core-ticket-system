from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from models.base import Base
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
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uuid: Mapped[str] = mapped_column(String(120), unique=True, default=lambda: str(uuid.uuid4()), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default=Priority.LOW, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=Status.OPEN, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    assigned_agent_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    user: Mapped["User"] = relationship(foreign_keys=[user_id])
    assigned_agent: Mapped["User"] = relationship(foreign_keys=[assigned_agent_id])
    assigned_department_id: Mapped[int] = mapped_column(ForeignKey("Department.id"), nullable=True)
    assigned_department: Mapped["Department"] = relationship(foreign_keys=[assigned_department_id])
    messages: Mapped[list["Message"]] = relationship(back_populates="ticket", cascade="all, delete")
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow(), onupdate=lambda: datetime.utcnow())