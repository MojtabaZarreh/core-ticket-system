from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from repositories.user_repository import UserRepository
from schemas.user import UserCreateSchema, UserDirectorySchema, UserDepartmentSummary, UserUpdateSchema
from models.user import Role
from fastapi import HTTPException
from repositories.department_repository import DepartmentRepository
from core.logger import logger
from core.redis import redis_client

class UserService:            
    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreateSchema):
        if data.role == Role.ADMIN and not data.department_id:
            raise HTTPException(status_code=400, detail="Department ID is required for admin users.")

        if data.role == Role.ADMIN:
            department = await DepartmentRepository.get_department_by_id(db=db, department_id=data.department_id)
            if department is None:
                raise HTTPException(status_code=404, detail="Department not found")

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
        try:
            redis_code = await redis_client.get(f"verify_email:{user_email}")
        except RedisError as exc:
            raise HTTPException(status_code=503, detail="Email verification temporarily unavailable") from exc
        if redis_code is None:
            return False 
        if int(redis_code) != code:
            return False

        verified = await UserRepository.mark_email_verified(db=db, email=user_email)
        if verified:
            try:
                await redis_client.delete(f"verify_email:{user_email}")
            except RedisError:
                logger.warning("Could not remove email verification code")
        return verified

    @staticmethod
    async def get_all_users(db: AsyncSession, limit: int, offset: int):
        users, total = await UserRepository.get_all_users(db=db, limit=limit, offset=offset)
        departments = await DepartmentRepository.get_user_departments(db=db, user_ids=[user.id for user in users])
        return [
            UserDirectorySchema.model_validate(user).model_copy(update={
                "departments": [UserDepartmentSummary.model_validate(department) for department in departments.get(user.id, [])]
            })
            for user in users
        ], total
    
    @staticmethod
    async def update_user(db: AsyncSession, data: UserUpdateSchema, user_uuid: str):
        try:
            user = await UserRepository.update_user(db=db, data=data, user_uuid=user_uuid)
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Conflicting user data") from exc
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    
    @staticmethod
    async def get_user_profile(db: AsyncSession, user_uuid: str):
        user = await UserRepository.get_user_by_uuid(db=db, data=user_uuid)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    
    @staticmethod
    async def deactivate_user(db: AsyncSession, user_uuid: str):
        user = await UserRepository.deactivate_user(db=db, user_uuid=user_uuid)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
