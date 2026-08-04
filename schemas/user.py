from pydantic import BaseModel, ConfigDict
from typing import Optional


class UserCreateSchema(BaseModel):
    username: str
    email: str
    phone: str
    password: str
    department_id: Optional[int] = None
    full_name: Optional[str] = None
    role: Optional[str] = "user"
    
class UserDetailSchema(BaseModel):
    id: int
    full_name: Optional[str] = None
    username: str
    role: str
    email: str
    
class UserResponseSchema(BaseModel):
    uuid: str
    username: str
    email: str
    phone: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)
    
class UserUpdateSchema(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    full_name: Optional[str] = None
    is_email_verified: Optional[bool] = False
    
class UserUpdateResponseSchema(BaseModel):
    detail: str
    data: UserResponseSchema
    
class UserCreateResponseSchema(BaseModel):
    detail: str
    data: UserResponseSchema
    
class UserCacheSchema(BaseModel):
    id: int
    uuid: str
    username: str
    email: str
    is_active: bool
    role: str