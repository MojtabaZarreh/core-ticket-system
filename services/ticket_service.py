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