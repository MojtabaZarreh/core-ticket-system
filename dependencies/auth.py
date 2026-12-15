import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import decode_access_token
from database.base import get_db
from models.user import User
from repositories.token_repository import TokenRepository
from repositories.user_repository import UserRepository


security = HTTPBearer()
optional_bearer = HTTPBearer(auto_error=False)
PANEL_ACCESS_COOKIE = "ticket_panel_access"


def require_panel_request(request: Request) -> None:
    if (
        request.headers.get("X-Panel-Request") != "1"
        or request.headers.get("Sec-Fetch-Site") not in (None, "same-origin")
    ):
        raise HTTPException(status_code=403, detail="Invalid panel request")


def get_access_credentials(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_bearer),
) -> HTTPAuthorizationCredentials:
    if credentials is not None:
        return credentials

    token = request.cookies.get(PANEL_ACCESS_COOKIE)
    if "Authorization" in request.headers or not token:
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        require_panel_request(request)
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(get_access_credentials),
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
