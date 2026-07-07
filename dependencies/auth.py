import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from core.security import decode_access_token
from repositories.user_repository import UserRepository
from repositories.token_repository import TokenRepository
from repositories.user_cache_repository import UserCacheRepository
from schemas.user import UserCacheSchema

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: AsyncSession = Depends(get_db)):
    token = credentials.credentials

    try:
        payload = decode_access_token(token)
        jti = payload.get("jti")

        if not jti:
            raise HTTPException(status_code=401, detail="Token payload invalid")

        if await TokenRepository.is_token_blacklisted(jti=jti):
            raise HTTPException(status_code=401, detail="Token is blacklisted")

        user_uuid = payload.get("sub")

        if not user_uuid:
            raise HTTPException(status_code=401, detail="Token payload invalid")

        cached_user = await UserCacheRepository.get_user(user_uuid=user_uuid)
        
        if not cached_user:
            user = await UserRepository.get_user_by_uuid(db=db, data=user_uuid)

            if not user:
                raise HTTPException(status_code=401, detail="User not found")

            user_data = {
                "id": user.id,
                "uuid": user.uuid,
                "username": user.username,
                "email": user.email,
                "is_active": user.is_active,
                "role": user.role
            }
    
            await UserCacheRepository.set_user(user_uuid=user_uuid, user_data=user_data)
            return UserCacheSchema(**user_data)

        return UserCacheSchema(**cached_user)

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")