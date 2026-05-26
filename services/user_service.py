from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema


class UserService:
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema):
        return await UserRepository.create_user(db, data)
    
    @staticmethod
    async def get_all_users(db: AsyncSession):
        return await UserRepository.get_all_users(db)