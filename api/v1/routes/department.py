from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from dependencies.pagination import PageLimit, PageOffset
from schemas.department import DepartmentListSchema, DepartmentUpdateSchema, DepartmentResponseSchema, DepartmentCreateSchema
from services.department_service import DepartmentService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["departments"])
DepartmentID = Annotated[int, Path(gt=0, le=2_147_483_647)]

@router.get("/", response_model=list[DepartmentListSchema])
async def get_all_departments(
    response: Response,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
    db: AsyncSession = Depends(get_db),
):
    departments, total = await DepartmentService.get_all_departments(db=db, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return departments

@router.post("/", response_model=DepartmentResponseSchema)
async def create_department(data: DepartmentCreateSchema, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.SUPERUSER))):
    result = await DepartmentService.create_department(db=db, data=data)
    return {
        "detail": "Department created successfully",
        "data": result
    }

@router.patch("/{department_id}", response_model=DepartmentResponseSchema)
async def update_department(department_id: DepartmentID, data: DepartmentUpdateSchema, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.SUPERUSER))):
    result = await DepartmentService.update_department(db=db, department_id=department_id, data=data)
    return {
        "detail": "Department updated successfully",
        "data": result
    }
    
@router.delete("/{department_id}")
async def delete_department(department_id: DepartmentID, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.SUPERUSER))):
    await DepartmentService.delete_department(db=db, department_id=department_id)
    return {"detail": "Department deleted successfully"}

@router.post("/{department_id}", dependencies=[Depends(require_roles(Role.SUPERUSER))])
async def assign_user_to_department(department_id: DepartmentID, user_id: Annotated[int, Query(gt=0, le=2_147_483_647)], db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await DepartmentService.assign_user_to_department(db=db, department_id=department_id, user_id=user_id)
    return {"detail": "User assigned to department"}
