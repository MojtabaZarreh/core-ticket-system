from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.department import DepartmentListSchema, DepartmentUpdateSchema, DepartmentResponseSchema, DepartmentCreateSchema
from services.department_service import DepartmentService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["departments"])

@router.get("/", response_model=list[DepartmentListSchema])
async def get_all_departments(db: AsyncSession = Depends(get_db)):
    return await DepartmentService.get_all_departments(db=db)

@router.post("/", response_model=DepartmentResponseSchema)
async def create_department(data: DepartmentCreateSchema, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.ADMIN))):
    result = await DepartmentService.create_department(db=db, data=data)
    return {
        "detail": "Department created successfully",
        "data": result
    }

@router.patch("/{department_id}", response_model=DepartmentResponseSchema)
async def update_department(department_id: int, data: DepartmentUpdateSchema, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.ADMIN))):
    result = await DepartmentService.update_department(db=db, department_id=department_id, data=data)
    return {
        "detail": "Department updated successfully",
        "data": result
    }
    
@router.delete("/{department_id}")
async def delete_department(department_id: int, db: AsyncSession = Depends(get_db), dependencies=Depends(require_roles(Role.ADMIN))):
    await DepartmentService.delete_department(db=db, department_id=department_id)
    return {"detail": "Department deleted successfully"}

@router.post("/{department_id}", dependencies=[Depends(require_roles(Role.ADMIN))])
async def assign_user_to_department(
    department_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await DepartmentService.assign_user_to_department(db=db, department_id=department_id, user_id=user_id)
    return {"detail": "User assigned to department"}
