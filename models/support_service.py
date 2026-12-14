from sqlalchemy import String, true
from sqlalchemy.orm import Mapped, mapped_column
from models.base import Base

class SupportService(Base):
    __tablename__ = "support_services"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    domain: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=true())
    api_key_hash: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)