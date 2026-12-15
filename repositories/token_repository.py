from sqlalchemy.ext.asyncio import AsyncSession
from models.token import RefreshToken
from sqlalchemy import select
from core.redis import redis_client
from core.security import hash_refresh_token

class TokenRepository:
    @staticmethod
    async def generate_refresh_token(db: AsyncSession, token: str, user_id: int):
        refresh_token = RefreshToken(user_id=user_id, token=hash_refresh_token(token))
        db.add(refresh_token)
        await db.flush()
        return refresh_token
    
    @staticmethod
    async def get_refresh_token(db: AsyncSession, token: str):
        result = await db.execute(select(RefreshToken).where(RefreshToken.token == hash_refresh_token(token)))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_refresh_token(db: AsyncSession, token: str, user_id: int):
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.token == hash_refresh_token(token),
                RefreshToken.user_id == user_id,
            )
        )
        refresh_token = result.scalar_one_or_none()
        if refresh_token:
            await db.delete(refresh_token)
            await db.commit()
    
    @staticmethod
    async def block_access_token(jti: str, ttl: int):
        await redis_client.set(f"blacklist: {jti}", "1", ex=ttl)
        
    @staticmethod
    async def is_token_blacklisted(jti: str):
        is_blacllisted = await redis_client.get(f"blacklist: {jti}")
        return is_blacllisted is not None