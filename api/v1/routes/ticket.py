from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from database.base import get_db
from schemas.ticket import TicketCreateSchema
from services.ticket_service import TicketService
from dependencies.permissions import require_roles
from models.user import Role

router = APIRouter(tags=["tickets"])

@router.post("/", response_model=TicketCreateSchema)
async def create_ticket(data: TicketCreateSchema, db: AsyncSession = Depends(get_db)):
    return await TicketService.create_ticket(db=db, data=data)


#git commit -m "Add ticket creation endpoint and service"