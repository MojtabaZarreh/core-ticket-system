from pydantic import BaseModel, ConfigDict
from typing import Optional


class UserCreateSchema(BaseModel):
    username: str
    email: str
    phone: str
    password: str
    full_name: Optional[str] = None
    role: Optional[str] = "user" 
    
class UserResponseSchema(BaseModel):
    id: int 
    username: str
    email: str
    phone: str
    full_name: Optional[str] = None
    role: Optional[str] = "user"
    
    model_config = ConfigDict(from_attributes=True)