from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict
from datetime import datetime
from schemas.user import UserDetailSchema

class MessageListSchema(BaseModel):
    content: str
    attachment_files: Optional[List[Dict]] = None
    sender: UserDetailSchema = Field(validation_alias="user")
    ticket_id: int
    created_at: datetime
        
    model_config = ConfigDict(from_attributes=True)

class MessageCreateSchema(BaseModel):
    content: str
    attachment_files: Optional[List[Dict]] = None
    ticket_id: int
    sender_id: int
    
class MessageCreateResponseSchema(BaseModel):
    detail: str
    data: MessageListSchema