import secrets
from datetime import datetime, timezone

from fastapi import BackgroundTasks, HTTPException
from redis.exceptions import RedisError
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.logger import logger
from core.redis import redis_client
from core.security import create_access_token, create_refresh_token, verify_password
from models.token import RefreshToken
from models.user import Role
from repositories.token_repository import TokenRepository
from repositories.user_repository import UserRepository
from schemas.auth import UserRegisterSchema
from schemas.user import UserCreateSchema
from tasks.email_tasks import send_email_in_background


class InvalidCredentials(Exception):
    pass


class StaffAccessRequired(Exception):
    pass


class AuthService:
    @staticmethod
    async def login(db: AsyncSession, username: str, password: str, *, staff_only: bool = False):
        user = await UserRepository.get_user_by_username(db, username)
        if not user or not user.is_active or not verify_password(password, user.hashed_password):
            raise InvalidCredentials()

        if staff_only and user.role not in (Role.ADMIN, Role.SUPERUSER):
            raise StaffAccessRequired()

        access_token = create_access_token({"id": user.id, "sub": user.uuid})
        refresh_token = create_refresh_token()
        await TokenRepository.generate_refresh_token(db=db, token=refresh_token, user_id=user.id)
        await db.commit()
        return {"access_token": access_token, "refresh_token": refresh_token}

    @staticmethod
    async def refresh(db: AsyncSession, refresh_token: str, *, staff_only: bool = False):
        current_token = await TokenRepository.get_refresh_token(db=db, token=refresh_token)
        if current_token is None or current_token.is_revoked or current_token.expires_at <= datetime.utcnow():
            raise InvalidCredentials()

        user = await UserRepository.get_user_by_id(db=db, data=current_token.user_id)
        if user is None or not user.is_active:
            raise InvalidCredentials()
        if staff_only and user.role not in (Role.ADMIN, Role.SUPERUSER):
            raise StaffAccessRequired()

        access_token = create_access_token({"id": user.id, "sub": user.uuid})
        result = await db.execute(
            update(RefreshToken)
            .where(RefreshToken.id == current_token.id, RefreshToken.is_revoked.is_(False))
            .values(is_revoked=True)
            .returning(RefreshToken.id)
        )
        if result.scalar_one_or_none() is None:
            raise InvalidCredentials()

        new_token = create_refresh_token()
        await TokenRepository.generate_refresh_token(db=db, token=new_token, user_id=user.id)
        await db.commit()
        return {"access_token": access_token, "refresh_token": new_token}

    @staticmethod
    async def logout(db: AsyncSession, jti: str, exp: int, refresh_token: str, user_id: int):
        await AuthService.revoke_access_token(jti=jti, exp=exp)
        await TokenRepository.delete_refresh_token(db=db, token=refresh_token, user_id=user_id)

    @staticmethod
    async def revoke_access_token(jti: str, exp: int):
        ttl = exp - int(datetime.now(timezone.utc).timestamp())
        if ttl > 0:
            try:
                await TokenRepository.block_access_token(jti=jti, ttl=ttl)
            except RedisError as exc:
                raise HTTPException(status_code=503, detail="Authentication temporarily unavailable") from exc

    @staticmethod
    async def send_verify_code(user_email: str, background_tasks: BackgroundTasks):
        verify_code = 100000 + secrets.randbelow(900000)
        try:
            await redis_client.set(f"verify_email:{user_email}", verify_code, ex=200)
            background_tasks.add_task(send_email_in_background, user_email, verify_code)
        except RedisError:
            logger.warning("Could not store email verification code")

    @staticmethod
    async def register(db: AsyncSession, data: UserRegisterSchema, background_tasks: BackgroundTasks):
        user_data = UserCreateSchema(**data.model_dump(), role=Role.USER)
        try:
            user = await UserRepository.create_user(db=db, data=user_data)
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Username, email or phone already exists") from exc
        await AuthService.send_verify_code(user.email, background_tasks)
        return user
