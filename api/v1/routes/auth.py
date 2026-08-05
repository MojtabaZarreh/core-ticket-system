from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from services.auth_service import AuthService
from services.auth_service import AuthService, InvalidCredentials
from fastapi import HTTPException
from database.base import get_db
from dependencies.permissions import require_roles
from models.user import Role
from schemas.auth import UserLoginSchema, UserLogoutSchema, UserRegisterSchema
from core.security import decode_access_token
from schemas.user import UserCreateResponseSchema
from fastapi import BackgroundTasks

router = APIRouter(tags=["auth"])

@router.post("/login")
async def login(data: UserLoginSchema, db: AsyncSession = Depends(get_db)):
    try:
        return await AuthService.login(db, username=data.username, password=data.password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
@router.post("/refresh")
async def refresh(refresh_token: str, db: AsyncSession = Depends(get_db)):
    try:
        return await AuthService.refresh(db, refresh_token=refresh_token)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
@router.post("/logout")
async def logout(data: UserLogoutSchema, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.USER, Role.ADMIN))):
    token_payload = decode_access_token(data.access_token)
    await AuthService.logout(db, jti=token_payload["jti"], exp=token_payload["exp"], refresh_token=data.refresh_token)
    raise HTTPException(status_code=200, detail="Logged out successfully")

@router.post("/register", response_model=UserCreateResponseSchema)
async def register(data: UserRegisterSchema, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    result = await AuthService.register(data=data, db=db, background_tasks=background_tasks)
    return {
        "detail": "Registration was successful", 
        "data": result
    }