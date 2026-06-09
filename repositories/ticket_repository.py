from sqlalchemy.ext.asyncio import AsyncSession
from models.ticket import Ticket
from schemas.ticket import TicketCreateSchema

class TicketRepository:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema) -> Ticket:
        print(data)
        ticket = Ticket(
            subject=data["subject"],
            priority=data["priority"],
            status=data["status"],
            user_id=data["user_id"],
            assigned_agent_id=data["assigned_agent_id"],
        )
        db.add(ticket)
        await db.commit()
        await db.refresh(ticket)
        return ticket