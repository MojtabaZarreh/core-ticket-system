from sqlalchemy.ext.asyncio import AsyncSession
from repositories.ticket_repository import TicketRepository
from schemas.ticket import TicketCreateSchema

class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema, current_user):
        ticket_data = data.model_dump()
        ticket_data["user_id"] = current_user.id
        return await TicketRepository.create_ticket(db=db, data=ticket_data)
    
    @staticmethod
    async def get_all_tickets(db: AsyncSession):
        tickets = await TicketRepository.get_all_tickets(db=db)
        return [
            {
                "uuid": t.uuid,
                "subject": t.subject,
                "status": t.status,
                "priority": t.priority,
                "user": t.user.full_name,
                "assigned_agent": t.assigned_agent.full_name if t.assigned_agent else None,
                "created_at": t.created_at
            }
            for t in tickets
        ]