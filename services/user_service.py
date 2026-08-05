from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema, UserUpdateSchema
from models.user import Role
from fastapi import HTTPException
from repositories.department_repository import DepartmentRepository
from core.redis import redis_client

class UserService:            
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema):
        try:
            if data.role == Role.ADMIN and not data.department_id:
                raise HTTPException(status_code=400, detail="Department ID is required for admin users.")
            
            user = await UserRepository.create_user(db=db, data=data)
                                    
            if data.role == Role.ADMIN:
                await DepartmentRepository.assign_user_to_department(db=db, user_id=user.id, department_id=data.department_id)
            await db.commit()
            return user
            
        except Exception as e:
            await db.rollback()
            raise HTTPException(status_code=500, detail=str(e))
    
    @staticmethod
    async def verify_user_email(db: AsyncSession, user_email: str, code: int):
        redis_code = await redis_client.get(f"verify_email:{user_email}")
        if redis_code is None:
            return False 
        if int(redis_code) == code:
            user = await UserRepository.get_user_by_email(db=db, data=user_email)
            if user is not None:
                await redis_client.delete(f"verify_email:{user_email}")
                await UserRepository.update_user(db=db, data=UserUpdateSchema(is_email_verified=True), user_uuid=user.uuid)
                return True
        return False
            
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