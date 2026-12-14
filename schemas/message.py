from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Literal, Optional, TYPE_CHECKING
from datetime import datetime
from schemas.user import UserDetailSchema

if TYPE_CHECKING:
    from models.message import Message

class MessageListSchema(BaseModel):
    content: str
    attachment_files: Optional[List[Dict]] = None
    sender: UserDetailSchema | None = Field(validation_alias="user")
    ticket_id: int
    created_at: datetime
        
    model_config = ConfigDict(from_attributes=True)

class MessageCreateSchema(BaseModel):
    content: str
    attachment_files: Optional[List[Dict]] = None
    sender_id: int
    
class MessageCreateResponseSchema(BaseModel):
    detail: str
    data: MessageListSchema


class ExternalReplyCreateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=3000)


class ExternalMessageResponse(BaseModel):
    uuid: str
    content: str
    sender: Literal["customer", "support"]
    created_at: datetime

    @classmethod
    def from_message(cls, message: "Message") -> "ExternalMessageResponse":
        return cls(
            uuid=message.uuid,
            content=message.content,
            sender="customer" if message.sender_id is None else "support",
            created_at=message.created_at,
        )
