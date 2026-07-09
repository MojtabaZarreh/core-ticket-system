from pydantic import BaseModel
from typing import Optional

class DepartmentListSchema(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    