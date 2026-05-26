from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.user import UserCreateSchema, UserResponseSchema
from services.user_service import UserService

router = APIRouter(tags=["users"])

@router.post("/")
async def create_user(data: UserCreateSchema,db: AsyncSession = Depends(get_db)):
    return await UserService.create_user(db=db, data=data)  

@router.get("/", response_model=list[UserResponseSchema])
async def get_all_users(db: AsyncSession = Depends(get_db)):
    return await UserService.get_all_users(db=db)