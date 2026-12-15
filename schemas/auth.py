from pydantic import BaseModel, Field

from schemas.user import UserAccountSchema


class UserRegisterSchema(UserAccountSchema):
    full_name: str = Field(min_length=1, max_length=100)


class UserLoginSchema(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=1024)


class UserTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RefreshTokenSchema(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=256)
