from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
    content: str
        
class TicketCreateResponse(BaseModel):
    subject: str
    priority: str
    status: str
    
class TicketResponseSchema(BaseModel):
    detail: str
    data: TicketCreateResponse
    
class TicketListSchema(BaseModel):
    uuid: str
    subject: str
    priority: str
    status: str
    user: str
    assigned_agent: Optional[str]
    created_at: datetime