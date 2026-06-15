from pydantic import BaseModel
from typing import Optional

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