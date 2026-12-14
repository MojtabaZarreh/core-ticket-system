from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Optional, TYPE_CHECKING
from datetime import datetime
from schemas.message import ExternalMessageResponse, MessageListSchema
from schemas.department import DepartmentDetailSchema
from schemas.support_service import SupportServiceSummary

if TYPE_CHECKING:
    from models.ticket import Ticket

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
    
class ExternalTicketDetailResponse(TicketCreateResponse):
    created_at: datetime
    updated_at: datetime
    messages: list[ExternalMessageResponse]

    @classmethod
    def from_ticket(cls, ticket: "Ticket") -> "ExternalTicketDetailResponse":
        messages = sorted(ticket.messages, key=lambda message: (message.created_at, message.id))
        return cls(
            uuid=ticket.uuid,
            subject=ticket.subject,
            priority=ticket.priority,
            status=ticket.status,
            created_at=ticket.created_at,
            updated_at=ticket.updated_at,
            messages=[ExternalMessageResponse.from_message(message) for message in messages],
        )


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
