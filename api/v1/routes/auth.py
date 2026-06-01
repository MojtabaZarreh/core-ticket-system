from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.auth import UserTokenResponse, UserLoginSchema
from services.auth_service import AuthService
from services.auth_service import AuthService, InvalidCredentials
from fastapi import HTTPException

router = APIRouter(tags=["auth"])

@router.post("/login")
async def login(db: AsyncSession, username: str, password: str):
    try:
        return await AuthService.login(db, username, password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")