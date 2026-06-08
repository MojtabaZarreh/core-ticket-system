from sqlalchemy.ext.asyncio import AsyncSession
from repositories.ticket_repository import TicketRepository
from schemas.ticket import TicketCreateSchema


class TicketService:
    @staticmethod
    async def create_ticket(db: AsyncSession, data: TicketCreateSchema):
        return await TicketRepository.create_ticket(db=db, data=data)
    