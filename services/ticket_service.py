from sqlalchemy.ext.asyncio import AsyncSession
from repositories.ticket_repository import TicketRepository
from schemas.ticket import TicketCreateSchema
from json import dump


class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema, current_user):
        ticket_data = data.model_dump()
        ticket_data["user_id"] = current_user.id
        return await TicketRepository.create_ticket(db=db, data=ticket_data)
    