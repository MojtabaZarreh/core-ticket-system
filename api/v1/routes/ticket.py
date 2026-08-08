from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.ticket import TicketCreateSchema, TicketResponseSchema, TicketListSchema, TicketDetailSchema, TicketUpdateSchema
from services.ticket_service import TicketService
from dependencies.permissions import require_roles
from models.user import Role
from services.message_service import MessageService
from schemas.message import MessageCreateSchema, MessageCreateResponseSchema

router = APIRouter(tags=["tickets"])

@router.post("/", response_model=TicketResponseSchema)
async def create_ticket(
    content: str = Form(...),
    subject: str = Form(...),
    assigned_department_id: int = Form(...),
    priority: str = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_roles(Role.USER))
):
    ticket_data = {
        "content": content,
        "subject": subject,
        "priority": priority,
        "assigned_department_id": assigned_department_id
    }
    ticket_data = TicketCreateSchema.model_validate(ticket_data)
    result = await TicketService.create_ticket(db=db, data=ticket_data, files=files, current_user=current_user)
    return {
        "detail": "Ticket created successfully",
        "data": result
    }
    
@router.get("/", response_model=list[TicketListSchema])
async def get_all_tickets(db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN, Role.USER))):
    user_id = current_user.id if current_user.role == Role.USER else None
    return await TicketService.get_all_tickets(db=db, user_id=user_id)

@router.post("/{ticket_uuid}", response_model=MessageCreateResponseSchema)
async def send_message(ticket_uuid: str, content: str = Form(...), files: list[UploadFile] = File(default=[]), db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.USER, Role.ADMIN))):
    ticket = await TicketService.get_ticket_by_uuid(db=db, data=ticket_uuid)
    if current_user.role == Role.ADMIN or current_user.id==ticket.user_id:
        message_data = {
            "content": content,
            "sender_id": current_user.id,
        }
        message_data = MessageCreateSchema.model_validate(message_data)
        result = await MessageService.create_message(db=db, data=message_data, files=files, ticket=ticket, current_user=current_user)
        return {
            "detail": "Message sent successfully.",
            "data": result
        }
    raise HTTPException(status_code=404, detail="Not found")

@router.get("/{ticket_uuid}", response_model=TicketDetailSchema)
async def get_ticket_by_uuid(ticket_uuid: str, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN, Role.USER))):
    ticket = await TicketService.get_ticket_by_uuid(db=db, data=ticket_uuid)
    if current_user.role == Role.ADMIN or current_user.id==ticket.user_id:
        return ticket
    raise HTTPException(status_code=403, detail="Access denied")


@router.patch("/{ticket_uuid}/close")
async def close_ticket(ticket_uuid: str, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.ADMIN))):
    await TicketService.close_ticket(db=db, ticket_uuid=ticket_uuid)
    raise HTTPException(status_code=200, detail="Ticket closed successfully")