from sqlalchemy.ext.asyncio import AsyncSession
from models.department import Department, UserDepartment
from sqlalchemy import select
from schemas.department import DepartmentUpdateSchema, DepartmentCreateSchema

class DepartmentRepository:
    @staticmethod
    async def get_all_departments(db: AsyncSession) -> list[Department]:
        stmt = select(Department)
        result = await db.execute(stmt)
        return result.scalars().all()
    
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
        result = await db.execute(select(Department).where(Department.id==department_id))
        department = result.scalar_one_or_none()
        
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
        result = await db.execute(select(Department).where(Department.id==department_id))
        department = result.scalar_one_or_none()
        
        if department:
            await db.delete(department)
            await db.commit()
            
    @staticmethod
    async def assign_user_to_department(db: AsyncSession, user_id: int, department_id: int):
        user_department = UserDepartment(
            user_id=user_id,
            department_id=department_id
        )
        db.add(user_department)
        await db.commit()