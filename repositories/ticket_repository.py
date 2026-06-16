from sqlalchemy.ext.asyncio import AsyncSession
from models.ticket import Ticket
from schemas.ticket import TicketCreateSchema
from sqlalchemy import select
from sqlalchemy.orm import selectinload

class TicketRepository:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema) -> Ticket:
        ticket = Ticket(
            subject=data["subject"],
            priority=data["priority"],
            user_id=data["user_id"]
        )
        db.add(ticket)
        await db.commit()
        await db.refresh(ticket)
        return ticket
    
    @staticmethod
    async def get_all_tickets(db: AsyncSession) -> list[Ticket]:
        stmt = (
            select(Ticket).options(selectinload(Ticket.user), selectinload(Ticket.assigned_agent))
        )
        result = await db.execute(stmt)
        return result.scalars().all()
    
    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, data: str):
        ticket_uuid = data
        stmt = (
            select(Ticket).options(selectinload(Ticket.messages), selectinload(Ticket.user)).where(Ticket.uuid==ticket_uuid)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()