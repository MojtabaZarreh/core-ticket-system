from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.message import MessageCreateResponseSchema, MessageCreateSchema
from services.message_service import MessageService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["messages"])

@router.post("/", response_model=MessageCreateResponseSchema)
async def create_message(
    content: str = Form(...),
    ticket_id: int = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.USER, Role.ADMIN))
):
        
    message_data = {
        "content": content,
        "ticket_id": ticket_id,
        "sender_id": current_user.id,
    }
    message_data = MessageCreateSchema.model_validate(message_data)
    result = await MessageService.create_message(db=db, data=message_data, files=files, current_user=current_user)
    return {
        "detail": "Message sent successfully.",
        "data": result
    }

# @router.get("/")
# async def get_all_messages(db: AsyncSession = Depends(get_db)):
#     return await MessageService.get_all_messages(db=db)