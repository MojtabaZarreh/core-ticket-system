from pydantic import BaseModel, ConfigDict
from typing import Optional

class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
    status: Optional[str] = "open"
    user_id: int
    assigned_agent_id: Optional[int] = None