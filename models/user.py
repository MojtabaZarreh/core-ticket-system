from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from models.base import Base
import uuid

class Role():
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
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
        
#alembic revision --autogenerate -m "Create full_name column in users table"
#alembic upgrade head