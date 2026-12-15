from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from repositories.department_repository import DepartmentRepository
from repositories.user_repository import UserRepository
from schemas.department import DepartmentUpdateSchema, DepartmentCreateSchema

class DepartmentService:
    @staticmethod 
    async def get_all_departments(db: AsyncSession, limit: int, offset: int):
        departments, total = await DepartmentRepository.get_all_departments(db=db, limit=limit, offset=offset)
        items = [
            {
                "id": d.id,
                "name": d.name,
                "description": d.description,
                "is_active": d.is_active
            }
            for d in departments
        ]
        return items, total
    
    @staticmethod
    async def create_department(db: AsyncSession, data: DepartmentCreateSchema):
        department = await DepartmentRepository.create_department(db=db, data=data)
        return department
        
    @staticmethod
    async def update_department(db: AsyncSession, department_id: int, data: DepartmentUpdateSchema):
        department = await DepartmentRepository.update_department(db=db, department_id=department_id, data=data)
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")
        return department
    
    @staticmethod
    async def delete_department(db: AsyncSession, department_id: int):
        try:
            deleted = await DepartmentRepository.delete_department(db=db, department_id=department_id)
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Department still has tickets or members") from exc
        if not deleted:
            raise HTTPException(status_code=404, detail="Department not found")

    @staticmethod
    async def assign_user_to_department(db: AsyncSession, department_id: int, user_id: int) -> None:
        department = await DepartmentRepository.get_department_by_id(db=db, department_id=department_id)
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")

        user = await UserRepository.get_user_by_id(db=db, data=user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        try:
            await DepartmentRepository.assign_user_to_department(db=db, department_id=department_id, user_id=user_id)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Could not assign user to department") from exc
