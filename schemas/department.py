from pydantic import BaseModel
from typing import Optional

class DepartmentDetailSchema(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool
    
class DepartmentListSchema(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

class DepartmentUpdateSchema(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    
class DepartmentUpdateResponseSchema(BaseModel):
    detail: str
    data: DepartmentDetailSchema