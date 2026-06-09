from pydantic import BaseModel
from typing import Optional
from schemas.user import UserResponseSchema


class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
    status: Optional[str] = "open"
    assigned_agent_id: Optional[int] = None
    
class TicketResponseSchema(BaseModel):
    subject: str
    priority: str
    status: str
    user_id: int
    assigned_agent_id: Optional[int] = None
    user: UserResponseSchema
    