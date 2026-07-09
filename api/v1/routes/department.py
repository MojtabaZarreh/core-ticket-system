from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.department import DepartmentListSchema
from services.department_service import DepartmentService

router = APIRouter(tags=["departments"])

@router.get("/", response_model=list[DepartmentListSchema])
async def get_all_departments(db: AsyncSession = Depends(get_db)):
    return await DepartmentService.get_all_departments(db=db)
    