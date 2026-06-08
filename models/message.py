from sqlalchemy import String, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from models.base import Base
import uuid
from datetime import datetime
from models.ticket import Ticket
from models.user import User

class Message(Base):
    __tablename__ = "messages"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uuid: Mapped[str] = mapped_column(String(120), unique=True, default=lambda: str(uuid.uuid4()), nullable=False)
    content: Mapped[str] = mapped_column(String(3000), nullable=False)
    attachment_files: Mapped[list[str]] = mapped_column(JSON, nullable=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    user: Mapped["User"] = relationship(foreign_keys=[sender_id])
    ticket: Mapped["Ticket"] = relationship(back_populates="messages")
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())