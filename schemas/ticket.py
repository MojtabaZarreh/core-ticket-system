from pydantic import BaseModel
from typing import Optional
from schemas.user import UserResponseSchema


class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
        
class TicketCreateResponse(BaseModel):
    subject: str
    priority: str
    status: str
    
class TicketResponseSchema(BaseModel):
    detail: str
    data: TicketCreateResponse