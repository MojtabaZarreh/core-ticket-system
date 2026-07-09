from sqlalchemy.ext.asyncio import AsyncSession
from repositories.department_repository import DepartmentRepository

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