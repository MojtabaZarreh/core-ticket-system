import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import decode_access_token
from database.base import get_db
from models.user import User
from repositories.token_repository import TokenRepository
from repositories.user_repository import UserRepository


security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    jti = payload.get("jti")
    user_uuid = payload.get("sub")
    if not jti or not user_uuid:
        raise HTTPException(status_code=401, detail="Token payload invalid")

    try:
        is_blacklisted = await TokenRepository.is_token_blacklisted(jti=jti)
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="Authentication temporarily unavailable") from exc

    if is_blacklisted:
        raise HTTPException(status_code=401, detail="Token is blacklisted")

    user = await UserRepository.get_user_by_uuid(db=db, data=user_uuid)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User is unavailable")
    return user
