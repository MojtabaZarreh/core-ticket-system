import jwt
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from core.rate_limit import limit_attempts
from core.security import decode_access_token
from database.base import get_db
from dependencies.auth import get_current_user, security
from models.user import User
from schemas.auth import RefreshTokenSchema, UserLoginSchema, UserRegisterSchema
from schemas.user import UserCreateResponseSchema
from services.auth_service import AuthService, InvalidCredentials


router = APIRouter(tags=["auth"])


@router.post("/login")
async def login(data: UserLoginSchema, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    client_host = request.client.host if request.client else "unknown"
    await limit_attempts("login", f"{client_host}:{data.username.casefold()}", limit=10, seconds=60)
    try:
        tokens = await AuthService.login(db, username=data.username, password=data.password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    response.headers["Cache-Control"] = "no-store"
    return tokens


@router.post("/refresh")
async def refresh(data: RefreshTokenSchema, response: Response, db: AsyncSession = Depends(get_db)):
    try:
        tokens = await AuthService.refresh(db, refresh_token=data.refresh_token)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    response.headers["Cache-Control"] = "no-store"
    return tokens


@router.post("/logout")
async def logout(
    data: RefreshTokenSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    try:
        token_payload = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    await AuthService.logout(
        db, jti=token_payload["jti"], exp=token_payload["exp"],
        refresh_token=data.refresh_token, user_id=current_user.id,
    )
    return {"detail": "Logged out successfully"}


@router.post("/register", response_model=UserCreateResponseSchema)
async def register(data: UserRegisterSchema, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    result = await AuthService.register(data=data, db=db, background_tasks=background_tasks)
    return {
        "detail": "Registration was successful",
        "data": result,
    }
