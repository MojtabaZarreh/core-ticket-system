from sqlalchemy.ext.asyncio import AsyncSession
from repositories.user_repository import UserRepository
from repositories.token_repository import TokenRepository
from core.security import verify_password, create_access_token, create_refresh_token
from datetime import datetime
from sqlalchemy import update
from models.token import RefreshToken
from datetime import datetime
from schemas.auth import UserRegisterSchema
import random
from core.redis import redis_client
from fastapi import BackgroundTasks
from tasks.email_tasks import send_email_in_background

class InvalidCredentials(Exception):
    pass

class AuthService:        
    @staticmethod
    async def login(db: AsyncSession, username: str, password: str):
        user = await UserRepository.get_user_by_username(db, username)
        
        if not user:
            raise InvalidCredentials()
        
        if user.is_active is False:
            raise InvalidCredentials()

        if not verify_password(password, user.hashed_password):
            raise InvalidCredentials()

        access_token = create_access_token(
            {
                "id": user.id,
                "sub": user.uuid
            }
        )
        
        raw_token = create_refresh_token()
        refresh_token = await TokenRepository.generate_refresh_token(db=db, token=raw_token, user_id=user.id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token.token
        }

    @staticmethod
    async def refresh(db:AsyncSession,refresh_token:str):
        db_refresh_token=await TokenRepository.get_refresh_token(db=db,token=refresh_token)
        if db_refresh_token is None:
            raise InvalidCredentials()
        
        if db_refresh_token.expires_at < datetime.utcnow():
            raise InvalidCredentials()

        stmt=update(RefreshToken).where(RefreshToken.id==db_refresh_token.id,RefreshToken.is_revoked==False).values(is_revoked=True)
        result=await db.execute(stmt)
        await db.commit()

        if result.rowcount==0:
            raise InvalidCredentials()

        token=create_refresh_token()
        new_refresh_token=await TokenRepository.generate_refresh_token(db=db, token=token, user_id=db_refresh_token.user_id)

        user=await UserRepository.get_user_by_id(db=db,data=db_refresh_token.user_id)
        if user is None:
            raise InvalidCredentials()

        access_token = create_access_token({"id":user.id,
                                            "sub":user.uuid})

        return {
            "access_token":access_token,
            "refresh_token":new_refresh_token.token
            }
        
    @staticmethod
    async def logout(db: AsyncSession, jti: str, exp: int, refresh_token: str):
        ttl = exp - int(datetime.utcnow().timestamp())
        await TokenRepository.block_access_token(jti=jti, ttl=ttl)
        await TokenRepository.delete_refresh_token(db=db, token=refresh_token)
    
    @staticmethod
    async def send_verify_code(user_email: str, background_tasks: BackgroundTasks):
        verify_code = random.randint(100000, 999999) 
        try:
            await redis_client.set(f"verify_email:{user_email}", verify_code, ex=200)
            background_tasks.add_task(send_email_in_background, user_email, verify_code)
        except Exception as e:
            print(f"Redis Error: {e}")
        
    @staticmethod
    async def register(db: AsyncSession, data: UserRegisterSchema, background_tasks: BackgroundTasks):
        user = await UserRepository.create_user(db=db, data=data)
        await AuthService.send_verify_code(user.email, background_tasks)
        return user