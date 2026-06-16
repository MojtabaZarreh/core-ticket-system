from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
from schemas.user import UserDetailSchema

class MessageListSchema(BaseModel):
    content: str
    attachment_files: Optional[List[Dict]] = None
    user: UserDetailSchema
    ticket_id: int
    created_at: datetime

class MessageCreateSchema(BaseModel):
    content: str
    ticket_id: int
    sender_id: int
    attachment_files: Optional[List[Dict]] = None