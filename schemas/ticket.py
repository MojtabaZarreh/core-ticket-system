from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Optional, TYPE_CHECKING
from datetime import datetime
from schemas.message import MessageListSchema
from schemas.department import DepartmentDetailSchema
from schemas.support_service import SupportServiceSummary

if TYPE_CHECKING:
    from models.message import Message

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
    assigned_department_id: int = Field(gt=0, le=2_147_483_647)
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

class ExternalTicketAttachmentResponse(BaseModel):
    filename: str
    path: str


class ExternalTicketMessageResponse(BaseModel):
    uuid: str
    content: str
    sender: Literal["customer", "support"]
    created_at: datetime
    attachment_files: list[ExternalTicketAttachmentResponse] | None = None

    @classmethod
    def from_message(cls, message: "Message", ticket_uuid: str) -> "ExternalTicketMessageResponse":
        attachment_base = f"/api/v1/integrations/tickets/{ticket_uuid}/messages/{message.uuid}/attachments"
        attachments = [
            ExternalTicketAttachmentResponse(
                filename=attachment.get("filename") or "attachment",
                path=f"{attachment_base}/{index}",
            )
            for index, attachment in enumerate(message.attachment_files or [])
        ]
        return cls(
            uuid=message.uuid,
            content=message.content,
            sender="customer" if message.sender_id is None else "support",
            created_at=message.created_at,
            attachment_files=attachments or None,
        )

class ExternalTicketDetailResponse(TicketCreateResponse):
    created_at: datetime
    updated_at: datetime
    messages: list[ExternalTicketMessageResponse]