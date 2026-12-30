from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserAccountSchema(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=1, max_length=20)
    password: str = Field(min_length=1, max_length=1024)
    full_name: str | None = Field(default=None, max_length=100)


class UserCreateSchema(UserAccountSchema):
    department_id: int | None = Field(default=None, gt=0, le=2_147_483_647)
    role: Literal["user", "admin", "agent"] = "user"


class InitialSuperuserSchema(UserAccountSchema):
    role: Literal["superuser"] = "superuser"
    
class UserDetailSchema(BaseModel):
    id: int
    full_name: Optional[str] = None
    username: str
    role: str
    email: str
    
class UserResponseSchema(BaseModel):
    id: int
    uuid: str
    username: str
    email: str
    phone: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)
    
class UserDepartmentSummary(BaseModel):
    id: int
    name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class UserDirectorySchema(UserResponseSchema):
    departments: list[UserDepartmentSummary] = Field(default_factory=list)


class UserUpdateSchema(BaseModel):
    username: str | None = Field(default=None, min_length=1, max_length=50)
    email: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, min_length=1, max_length=20)
    password: str | None = Field(default=None, min_length=1, max_length=1024)
    full_name: str | None = Field(default=None, max_length=100)


class VerifyEmailSchema(BaseModel):
    user_email: str = Field(min_length=1, max_length=100)
    code: int = Field(ge=100000, le=999999)
    
class UserUpdateResponseSchema(BaseModel):
    detail: str
    data: UserResponseSchema
    
class UserCreateResponseSchema(BaseModel):
    detail: str
    data: UserResponseSchema
