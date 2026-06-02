from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from services.auth_service import AuthService
from services.auth_service import AuthService, InvalidCredentials
from fastapi import HTTPException
from database.base import get_db

router = APIRouter(tags=["auth"])

@router.post("/login")
async def login(username: str, password: str, db: AsyncSession = Depends(get_db)):
    try:
        return await AuthService.login(db, username, password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
@router.post("/refresh")
async def refresh(refresh_token: str, db: AsyncSession = Depends(get_db)):
    try:
        return await AuthService.refresh(db, refresh_token)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail="Invalid credentials")