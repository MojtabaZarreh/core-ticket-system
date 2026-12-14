from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Optional
from datetime import datetime
from schemas.message import MessageListSchema
from schemas.department import DepartmentDetailSchema
from schemas.support_service import SupportServiceSummary

class TicketDetailSchema(BaseModel):
    id: int
    uuid: str
    subject: str
    priority: str
    status: str
    assigned_agent_id: Optional[int] = None
    assigned_department: DepartmentDetailSchema | None = None
    messages: list[MessageListSchema]
    external_user_id: str | None = None
    support_service: SupportServiceSummary | None = None
    created_at: datetime
    updated_at: datetime

class TicketCreateSchema(BaseModel):
    subject: str
    priority: Optional[str] = "low"
    assigned_department_id: int
    content: str
        
class ExternalTicketCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1, max_length=3000)
    priority: Literal["low", "medium", "high"] = "low"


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
    user: str | None
    assigned_agent: Optional[str]
    assigned_department: str | None
    support_service: SupportServiceSummary | None = None
    created_at: datetime

class ExternalTicketMessageResponse(BaseModel):
    uuid: str
    content: str
    sender: Literal["customer", "support"]
    created_at: datetime

class ExternalTicketDetailResponse(TicketCreateResponse):
    created_at: datetime
    updated_at: datetime
    messages: list[ExternalTicketMessageResponse]