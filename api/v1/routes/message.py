from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.message import MessageCreateSchema
from services.message_service import MessageService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["messages"])

@router.post("/")
async def create_ticket(data: MessageCreateSchema, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.USER, Role.ADMIN))):
    result = await MessageService.create_message(db=db, data=data, current_user=current_user)
    return result

@router.get("/")
async def get_all_messages(db: AsyncSession = Depends(get_db)):
    return await MessageService.get_all_messages(db=db)