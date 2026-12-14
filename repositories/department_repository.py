from sqlalchemy.ext.asyncio import AsyncSession
from models.department import Department, UserDepartment
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from schemas.department import DepartmentUpdateSchema, DepartmentCreateSchema

class DepartmentRepository:
    @staticmethod
    async def get_all_departments(db: AsyncSession) -> list[Department]:
        stmt = select(Department)
        result = await db.execute(stmt)
        return result.scalars().all()
    
    @staticmethod
    async def get_department_by_id(db: AsyncSession, department_id: int) -> Department | None:
        return await db.get(Department, department_id)

    @staticmethod
    async def create_department(db: AsyncSession, data: DepartmentCreateSchema) -> Department:
        department = Department(
            name=data.name,
            description=data.description,
            is_active=data.is_active
        )
        
        db.add(department)
        await db.commit() 
        await db.refresh(department)
        return department
    
    
    @staticmethod
    async def update_department(db: AsyncSession, department_id: int, data: DepartmentUpdateSchema):
        department = await DepartmentRepository.get_department_by_id(db=db, department_id=department_id)
        
        if not department:
            return None
        
        update_data = data.model_dump(exclude_unset=True, exclude_none=True)
        
        for field, value in update_data.items():
            setattr(department, field, value)
        
        await db.commit()
        await db.refresh(department)
        
        return department
    
    @staticmethod 
    async def delete_department(db: AsyncSession, department_id: int):
        department = await DepartmentRepository.get_department_by_id(db=db, department_id=department_id)
        
        if department:
            await db.delete(department)
            await db.commit()

    @staticmethod
    async def assign_user_to_department(db: AsyncSession, user_id: int, department_id: int) -> None:
        stmt = (
            insert(UserDepartment)
            .values(user_id=user_id, department_id=department_id)
            .on_conflict_do_nothing(constraint="uq_user_department")
        )
        await db.execute(stmt)
