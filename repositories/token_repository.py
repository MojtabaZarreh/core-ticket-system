from unittest import result

from sqlalchemy.ext.asyncio import AsyncSession
from models.token import RefreshToken, BlackListedToken
from sqlalchemy import select

class TokenRepository:
    
    @staticmethod
    async def generate_refresh_token(db: AsyncSession, token: str, user_id: int):
        refresh_token = RefreshToken(user_id=user_id, token=token)
        db.add(refresh_token)
        await db.commit()
        await db.refresh(refresh_token)
        return refresh_token
    
    @staticmethod
    async def get_refresh_token(db: AsyncSession, token: str):
        result = await db.execute(select(RefreshToken).where(RefreshToken.token==token))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_refresh_token(db: AsyncSession, token: str):
        result = await db.execute(select(RefreshToken).where(RefreshToken.token==token))
        refresh_token = result.scalar_one_or_none()
        if refresh_token:
            await db.delete(refresh_token)
            await db.commit()
    
    @staticmethod
    async def block_access_token(db: AsyncSession, token: str):
        blacklisted_token = BlackListedToken(token=token)
        db.add(blacklisted_token)
        await db.commit()
        await db.refresh(blacklisted_token)
        
    @staticmethod
    async def is_token_blacklisted(db: AsyncSession, token: str):
        result = await db.execute(select(BlackListedToken).where(BlackListedToken.token==token))
        return result.scalar()