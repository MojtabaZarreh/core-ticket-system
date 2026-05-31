from pydantic import BaseModel
from typing import Optional

class UserRegisterSchema(BaseModel):
    username: str
    full_name: str
    email: str
    password: str
    
class UserLoginSchema(BaseModel):
    username: str
    password: str
    
class UserTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"