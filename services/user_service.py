from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema, UserUpdateSchema
from models.user import Role
from fastapi import HTTPException
from repositories.department_repository import DepartmentRepository
from core.redis import redis_client

class UserService:            
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema):
        if data.role == Role.ADMIN and not data.department_id:
            raise HTTPException(status_code=400, detail="Department ID is required for admin users.")

        try:
            user = await UserRepository.create_user(db=db, data=data)
            if data.role == Role.ADMIN:
                await DepartmentRepository.assign_user_to_department(
                    db=db, user_id=user.id, department_id=data.department_id
                )
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Conflicting user or department data") from exc
        return user

    @staticmethod
    async def verify_user_email(db: AsyncSession, user_email: str, code: int):
        redis_code = await redis_client.get(f"verify_email:{user_email}")
        if redis_code is None:
            return False 
        if int(redis_code) != code:
            return False

        verified = await UserRepository.mark_email_verified(db=db, email=user_email)
        if verified:
            await redis_client.delete(f"verify_email:{user_email}")
        return verified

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
