from sqlalchemy.ext.asyncio import AsyncSession
from models.department import Department
from sqlalchemy import select
from schemas.department import DepartmentListSchema

class DepartmentRepository:
    @staticmethod
    async def get_all_departments(db: AsyncSession) -> list[Department]:
        stmt = select(Department)
        result = await db.execute(stmt)
        return result.scalars().all()