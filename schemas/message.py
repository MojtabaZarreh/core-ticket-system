from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict
from datetime import datetime
from schemas.user import UserDetailSchema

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
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )
    content: str = Field(min_length=1, max_length=3000)