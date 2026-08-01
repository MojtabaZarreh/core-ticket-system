from sqlalchemy.ext.asyncio import AsyncSession
from models.ticket import Ticket
from schemas.ticket import TicketCreateSchema, TicketUpdateSchema
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from models.message import Message

class TicketRepository:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema) -> Ticket:
        ticket = Ticket(
            subject=data["subject"],
            priority=data["priority"],
            assigned_department_id=data["assigned_department_id"],
            user_id=data["user_id"]
        )
        db.add(ticket)
        await db.flush()
        return ticket
    
    @staticmethod
    async def get_all_tickets(db: AsyncSession, user_id: int | None=None) -> list[Ticket]:
        stmt = (
            select(Ticket).options(selectinload(Ticket.user), selectinload(Ticket.assigned_agent), selectinload(Ticket.assigned_department))
        )
        
        if user_id is not None:
            stmt = stmt.where(Ticket.user_id == user_id)
            
        result = await db.execute(stmt)
        return result.scalars().all()
    
    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, data: str):
        ticket_uuid = data
        stmt = (
            select(Ticket).options(selectinload(Ticket.messages).selectinload(Message.user), selectinload(Ticket.user), 
                                   selectinload(Ticket.assigned_agent), selectinload(Ticket.assigned_department)).where(Ticket.uuid==ticket_uuid)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_ticket_by_id(db: AsyncSession, data: int):
        ticket_id = data
        stmt = (
            select(Ticket).options(selectinload(Ticket.messages).selectinload(Message.user), selectinload(Ticket.user), 
                                   selectinload(Ticket.assigned_agent), selectinload(Ticket.assigned_department)).where(Ticket.id==ticket_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update_ticket(db: AsyncSession, ticket_id: id, data: TicketUpdateSchema):
        result = await db.execute(select(Ticket).where(Ticket.id==ticket_id))
        ticket = result.scalar_one_or_none()
        
        if not ticket:
            return None
        
        update_data = data.model_dump(exclude_unset=True, exclude_none=True)

        for filed, value in update_data.items():
            setattr(ticket, filed, value)
        
        await db.commit()
        await db.refresh(ticket)
        
        return ticket