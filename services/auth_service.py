import secrets
from datetime import datetime, timezone

from fastapi import BackgroundTasks
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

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


class AuthService:
    @staticmethod
    async def login(db: AsyncSession, username: str, password: str):
        user = await UserRepository.get_user_by_username(db, username)
        if not user or not user.is_active or not verify_password(password, user.hashed_password):
            raise InvalidCredentials()

        access_token = create_access_token({"id": user.id, "sub": user.uuid})
        refresh_token = await TokenRepository.generate_refresh_token(
            db=db, token=create_refresh_token(), user_id=user.id
        )
        await db.commit()
        return {"access_token": access_token, "refresh_token": refresh_token.token}

    @staticmethod
    async def refresh(db: AsyncSession, refresh_token: str):
        current_token = await TokenRepository.get_refresh_token(db=db, token=refresh_token)
        if current_token is None or current_token.is_revoked or current_token.expires_at <= datetime.utcnow():
            raise InvalidCredentials()

        user = await UserRepository.get_user_by_id(db=db, data=current_token.user_id)
        if user is None or not user.is_active:
            raise InvalidCredentials()

        access_token = create_access_token({"id": user.id, "sub": user.uuid})
        result = await db.execute(
            update(RefreshToken)
            .where(RefreshToken.id == current_token.id, RefreshToken.is_revoked.is_(False))
            .values(is_revoked=True)
            .returning(RefreshToken.id)
        )
        if result.scalar_one_or_none() is None:
            raise InvalidCredentials()

        new_token = await TokenRepository.generate_refresh_token(
            db=db, token=create_refresh_token(), user_id=user.id
        )
        await db.commit()
        return {"access_token": access_token, "refresh_token": new_token.token}

    @staticmethod
    async def logout(db: AsyncSession, jti: str, exp: int, refresh_token: str):
        ttl = exp - int(datetime.now(timezone.utc).timestamp())
        if ttl > 0:
            await TokenRepository.block_access_token(jti=jti, ttl=ttl)
        await TokenRepository.delete_refresh_token(db=db, token=refresh_token)

    @staticmethod
    async def send_verify_code(user_email: str, background_tasks: BackgroundTasks):
        verify_code = 100000 + secrets.randbelow(900000)
        try:
            await redis_client.set(f"verify_email:{user_email}", verify_code, ex=200)
            background_tasks.add_task(send_email_in_background, user_email, verify_code)
        except Exception as exc:
            print(f"Redis Error: {exc}")

    @staticmethod
    async def register(db: AsyncSession, data: UserRegisterSchema, background_tasks: BackgroundTasks):
        user_data = UserCreateSchema(**data.model_dump(), role=Role.USER)
        user = await UserRepository.create_user(db=db, data=user_data)
        await db.commit()
        await AuthService.send_verify_code(user.email, background_tasks)
        return user
