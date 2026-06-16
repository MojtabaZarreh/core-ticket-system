from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.ticket import TicketCreateSchema, TicketResponseSchema, TicketListSchema, TicketDetailSchema
from services.ticket_service import TicketService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["tickets"])

@router.post("/", response_model=TicketResponseSchema)
async def create_ticket(data: TicketCreateSchema, db: AsyncSession = Depends(get_db), current_user=Depends(require_roles(Role.USER))):
    result = await TicketService.create_ticket(db=db, data=data, current_user=current_user)
    return {
        "detail": "Ticket created successfully",
        "data": result
    }
    
@router.get("/", response_model=list[TicketListSchema])
async def get_all_tickets(db: AsyncSession = Depends(get_db)):
    return await TicketService.get_all_tickets(db=db)

@router.get("/{ticket_uuid}", response_model=TicketDetailSchema)
async def get_ticket_by_uuid(ticket_uuid: str, db: AsyncSession = Depends(get_db)):
    return await TicketService.get_ticket_by_uuid(db=db, data=ticket_uuid)