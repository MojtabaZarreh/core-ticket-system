from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from schemas.message import MessageListSchema
from schemas.department import DepartmentDetailSchema
class TicketDetailSchema(BaseModel):
    id: int
    uuid: str
    subject: str
    priority: str
    status: str
    assigned_agent_id: Optional[int] = None
    assigned_department: DepartmentDetailSchema
    messages: list[MessageListSchema]
    created_at: datetime
    updated_at: datetime

class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
    assigned_department_id: int
    content: str
        
class TicketCreateResponse(BaseModel):
    uuid: str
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
    assigned_department: str
    created_at: datetime
    
class TicketUpdateSchema(BaseModel):
    assigned_agent_id: Optional[int] = None
    status: str