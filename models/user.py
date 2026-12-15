from sqlalchemy import Boolean, String, false
from sqlalchemy.orm import Mapped, mapped_column
from models.base import Base
import uuid
from datetime import datetime

class Role:
    ADMIN = "admin"
    USER = "user"
    AGENT = "agent"

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    uuid: Mapped[str] = mapped_column(String(120), unique=True, default=lambda: str(uuid.uuid4()), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=True) 
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default=Role.USER)
    has_global_ticket_access: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false()
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    joined_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    
    
#alembic revision --autogenerate -m "add ticket and message tabels"
#alembic upgrade head

#git commit -m "add ticket and message models and run migration"