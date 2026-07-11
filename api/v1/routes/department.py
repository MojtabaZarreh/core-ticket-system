from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.department import DepartmentListSchema, DepartmentUpdateSchema, DepartmentUpdateResponseSchema
from services.department_service import DepartmentService

router = APIRouter(tags=["departments"])

@router.get("/", response_model=list[DepartmentListSchema])
async def get_all_departments(db: AsyncSession = Depends(get_db)):
    return await DepartmentService.get_all_departments(db=db)

@router.patch("/{department_id}", response_model=DepartmentUpdateResponseSchema)
async def update_department(department_id: int, data: DepartmentUpdateSchema, db: AsyncSession = Depends(get_db)):
    result = await DepartmentService.update_department(db=db, department_id=department_id, data=data)
    return {
        "detail": "Department updated successfully",
        "data": result
    }
    
@router.delete("/{department_id}")
async def delete_department(department_id: int, db: AsyncSession = Depends(get_db)):
    await DepartmentService.delete_department(db=db, department_id=department_id)
    return {"detail": "Department deleted successfully"}    