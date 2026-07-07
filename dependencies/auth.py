from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from core.security import decode_access_token
from repositories.user_repository import UserRepository
from repositories.token_repository import TokenRepository
import jwt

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

        user = await UserRepository.get_user_by_uuid(db=db, data=user_uuid)

        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        return user

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")