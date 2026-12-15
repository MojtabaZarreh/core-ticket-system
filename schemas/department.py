from pydantic import BaseModel, Field
from typing import Optional

class DepartmentCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(max_length=500)
    is_active: bool = True

class DepartmentDetailSchema(BaseModel):
    id: int
    name: str
    description: str | None
    is_active: bool
    
class DepartmentListSchema(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    is_active: bool

class DepartmentUpdateSchema(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=500)
    is_active: Optional[bool] = None
    
class DepartmentResponseSchema(BaseModel):
    detail: str
    data: DepartmentDetailSchema