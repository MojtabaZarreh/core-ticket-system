from sqlalchemy.ext.asyncio import AsyncSession
from repositories.ticket_repository import TicketRepository
from repositories.message_repository import MessageRepository
from schemas.ticket import TicketCreateSchema

class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema, current_user):
        async with db.begin():
            ticket_data = data.model_dump()
            ticket_data["user_id"] = current_user.id
            ticket = await TicketRepository.create_ticket(db=db, data=ticket_data)
            await MessageRepository.create_message(db=db, data={
                                                    "content": data.content,
                                                    "ticket_id": ticket.id,
                                                    "sender_id": current_user.id})
            return ticket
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
        
    @staticmethod
    async def get_ticket_by_uuid(db: AsyncSession, data: str):
        ticket = await TicketRepository.get_ticket_by_uuid(db=db, data=data)
        return ticket
