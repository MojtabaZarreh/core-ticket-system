from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from core.rate_limit import limit_attempts
from database.base import get_db
from dependencies.pagination import PageLimit, PageOffset
from schemas.user import UserCreateSchema, UserResponseSchema, UserDirectorySchema, UserUpdateSchema, UserUpdateResponseSchema, UserCreateResponseSchema, VerifyEmailSchema
from services.user_service import UserService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["users"])

@router.get("/", response_model=list[UserDirectorySchema])
async def get_all_users(
    response: Response,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.SUPERUSER)),
):
    users, total = await UserService.get_all_users(db=db, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return users

@router.get("/{user_uuid}", response_model=UserResponseSchema)
async def get_user_profile(user_uuid: str, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN, Role.USER, Role.SUPERUSER))):
    if current_user.uuid != user_uuid and current_user.role != Role.SUPERUSER:
        raise HTTPException(status_code=403, detail="You do not have access to view another user's profile")
    
    return await UserService.get_user_profile(db=db, user_uuid=user_uuid)

@router.post("/", response_model=UserCreateResponseSchema)
async def create_user(data: UserCreateSchema, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.SUPERUSER))):
    result = await UserService.create_user(db=db, data=data)
    
    return {
        "detail": "User created successfully",
        "data": result
    }

@router.patch("/{user_uuid}", response_model=UserUpdateResponseSchema)
async def update_user(user_uuid: str, data: UserUpdateSchema, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN, Role.USER, Role.SUPERUSER))):
    if current_user.uuid != user_uuid and current_user.role != Role.SUPERUSER:
        raise HTTPException(status_code=403, detail="You are not allowed to update this user")
    
    result = await UserService.update_user(db=db, data=data, user_uuid=user_uuid)
    return {
        "detail": "User updated successfully", 
        "data": result
    }
    
@router.post("/deactivate/{user_uuid}", response_model=UserUpdateResponseSchema)
async def deactivate_user(user_uuid: str, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.SUPERUSER))):
    if current_user.uuid == user_uuid:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account")
    result = await UserService.deactivate_user(db=db, user_uuid=user_uuid)
    return {
        "detail": "User updated successfully", 
        "data": result
    }
    
@router.post("/verify-email")
async def verify_user_email(data: VerifyEmailSchema, db: AsyncSession = Depends(get_db)):
    await limit_attempts("verify_email", data.user_email.casefold(), limit=5, seconds=200)
    is_verified = await UserService.verify_user_email(db=db, user_email=data.user_email, code=data.code)
    if is_verified:
        return {"detail": "Email verified successfully"}
    else:
        raise HTTPException(status_code=400, detail="Invalid verification code or email")
