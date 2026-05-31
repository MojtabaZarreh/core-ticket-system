from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.auth import UserTokenResponse, UserLoginSchema
from services.auth_service import AuthService

router = APIRouter(tags=["auth"])

@router.post("/login", response_model=UserTokenResponse)
async def login(data: UserLoginSchema, db: AsyncSession = Depends(get_db)):
    return await AuthService.login(db=db, username=data.username, password=data.password)