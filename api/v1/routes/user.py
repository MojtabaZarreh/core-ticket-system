from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.user import UserCreateSchema, UserResponseSchema, UserUpdateSchema, UserUpdateResponseSchema
from services.user_service import UserService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["users"])

@router.post("/")
async def create_user(data: UserCreateSchema,db: AsyncSession = Depends(get_db)):
    return await UserService.create_user(db=db, data=data)  

@router.get("/", response_model=list[UserResponseSchema])
async def get_all_users(db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN))):
    return await UserService.get_all_users(db=db)

@router.patch("/{user_id}", response_model=UserUpdateResponseSchema)
async def update_user(user_id: int, data: UserUpdateSchema, db: AsyncSession = Depends(get_db)):
    result = await UserService.update_user(db=db, data=data, user_id=user_id)
    return {
        "detail": "User updated successfully", 
        "data": result
    }