from sqlalchemy.ext.asyncio import AsyncSession
from models.user import User
from schemas.user import UserCreateSchema
from sqlalchemy import select, delete

class UserRepository:
    
    @staticmethod
    async def get_user_by_username(db: AsyncSession, data: str):
        username = data
        result = await db.execute(select(User).where(User.username==username))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema) -> User:
        username = data.email if data.username is None else data.username
        user = User(
            username=username,
            email=data.email,
            phone=data.phone,
            hashed_password=data.password,
            full_name=data.full_name,
            role=data.role
        )

        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user
    
    @staticmethod
    async def get_all_users(db: AsyncSession) -> list[User]:
        result = await db.execute(select(User))
        return result.scalars().all()