from sqlalchemy.ext.asyncio import AsyncSession
from repositories.department_repository import DepartmentRepository
from schemas.department import DepartmentUpdateSchema, DepartmentCreateSchema

class DepartmentService:
    @staticmethod 
    async def get_all_departments(db: AsyncSession):
        departments = await DepartmentRepository.get_all_departments(db=db)
        return [
            {
                "id": d.id,
                "name": d.name,
                "description": d.description
            }
            for d in departments
        ]
    
    @staticmethod
    async def create_department(db: AsyncSession, data: DepartmentCreateSchema):
        department = await DepartmentRepository.create_department(db=db, data=data)
        return department
        
    @staticmethod
    async def update_department(db: AsyncSession, department_id: int, data: DepartmentUpdateSchema):
        return await DepartmentRepository.update_department(db=db, department_id=department_id, data=data)
    
    @staticmethod
    async def delete_department(db: AsyncSession, department_id: int):
        return await DepartmentRepository.delete_department(db=db, department_id=department_id)

    @staticmethod
    async def assign_user_to_department(db: AsyncSession, department_id: int, user_id: int):
         return await DepartmentRepository.assign_user_to_department(db=db, department_id=department_id, user_id=user_id)