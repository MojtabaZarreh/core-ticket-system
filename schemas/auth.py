from pydantic import BaseModel

class UserRegisterSchema(BaseModel):
    username: str
    full_name: str
    email: str
    phone: str
    password: str
    
class UserLoginSchema(BaseModel):
    username: str
    password: str
    
class UserTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    
class UserLogoutSchema(BaseModel):
    access_token: str
    refresh_token: str