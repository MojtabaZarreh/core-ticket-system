from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema, UserUpdateSchema


class UserService:
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema):
        return await UserRepository.create_user(db=db, data=data)
    
    @staticmethod
    async def get_all_users(db: AsyncSession):
        return await UserRepository.get_all_users(db=db)
    
    @staticmethod
    async def update_user(db: AsyncSession, data: UserUpdateSchema, user_uuid: str):
        return await UserRepository.update_user(db=db, data=data, user_uuid=user_uuid)
    
    @staticmethod
    async def get_user_profile(db: AsyncSession, user_uuid: str):
        return await UserRepository.get_user_by_uuid(db=db, data=user_uuid)
    
    @staticmethod
    async def deactivate_user(db: AsyncSession, user_uuid: str):
        return await UserRepository.deactivate_user(db=db, user_uuid=user_uuid)