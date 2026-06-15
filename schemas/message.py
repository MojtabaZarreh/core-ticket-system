from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MessageListSchema(BaseModel):
    content: str
    ticket_id: int

class MessageCreateSchema(BaseModel):
    uuid: str
    content: str
    ticket_id: int
    sender_id: int
    created_at: datetime