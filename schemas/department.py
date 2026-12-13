from pydantic import BaseModel
from typing import Optional

class DepartmentCreateSchema(BaseModel):
    name: str
    description: str
    is_active: Optional[bool] = True

class DepartmentDetailSchema(BaseModel):
    id: int
    name: str
    description: str | None
    is_active: bool
    
class DepartmentListSchema(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

class DepartmentUpdateSchema(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    
class DepartmentResponseSchema(BaseModel):
    detail: str
    data: DepartmentDetailSchema